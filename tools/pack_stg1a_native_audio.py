#!/usr/bin/env python3
"""Append native area-4 player damage to the preserved campaign PCM bank."""
import argparse
from collections import Counter
import hashlib
import heapq
import json
import struct
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE_SIZE = 12288
BASE_SHA256 = 'e9b9e6f6eb6f9948ebd4e9c0ed2c805d75cde46b9c9b842dfccdbbe037ce3eaa'


def compress_bank(bank):
    """Canonical Huffman over XOR with the preceding byte; boot-only decode."""
    delta = bytes(value ^ previous for previous, value in zip(bytes((0,)) + bank, bank))
    frequencies = Counter(delta)
    heap = [(count, [value]) for value, count in frequencies.items()]
    heapq.heapify(heap)
    lengths = {value: 0 for value in frequencies}
    while len(heap) > 1:
        count_a, a = heapq.heappop(heap)
        count_b, b = heapq.heappop(heap)
        for value in a + b:
            lengths[value] += 1
        heapq.heappush(heap, (count_a + count_b, a + b))
    assert max(lengths.values()) <= 15
    ordered = sorted(lengths, key=lambda value: (lengths[value], value))
    counts = [sum(length == bits for length in lengths.values()) for bits in range(16)]
    code, previous_bits, codes = 0, 0, {}
    for value in ordered:
        bits = lengths[value]
        code <<= bits - previous_bits
        codes[value] = (code, bits)
        code += 1
        previous_bits = bits
    packed = bytearray(struct.pack('>16H', *counts) + bytes(ordered) + bytes(256-len(ordered)))
    pending, remaining = 0, 0
    for value in delta:
        code, bits = codes[value]
        pending = (pending << bits) | code
        remaining += bits
        while remaining >= 8:
            remaining -= 8
            packed.append((pending >> remaining) & 255)
    if remaining:
        packed.append((pending << (8-remaining)) & 255)
    # Independent decoder follows the Sub CPU's canonical-code search.
    decoded, cursor, previous = bytearray(), 288*8, 0
    for _ in bank:
        code, first, index = 0, 0, 0
        for bits in range(1, 16):
            code = (code << 1) | ((packed[cursor//8] >> (7-cursor%8)) & 1)
            cursor += 1
            count = counts[bits]
            if code < first + count:
                previous ^= packed[32 + index + code - first]
                decoded.append(previous)
                break
            index += count
            first = (first+count) << 1
        else:
            raise AssertionError('invalid compressed code')
    assert decoded == bank, 'lossless compression round trip'
    return bytes(packed)


def augment(bank, source):
    base = bank[:BASE_SIZE]
    assert len(base) == BASE_SIZE and hashlib.sha256(base).hexdigest() == BASE_SHA256
    trace = json.loads((source / 'trace.json').read_text())
    assert trace['cdda_volume'] == 0 and trace['input'] == '1=right,142=left,181=idle'
    ram = (source / 'base-ram.bin').read_bytes()
    assert ram[316*8192+0x4eb] == 0 and ram[317*8192+0x4eb] == 90
    with wave.open(str(source / 'audio.wav')) as wav:
        assert (wav.getframerate(), wav.getsampwidth(), wav.getnchannels()) == (44100, 2, 2)
        stereo = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').reshape(-1, 2).astype(float)
    audio = stereo.mean(axis=1)
    boundaries = np.cumsum([0] + [r['audio_samples'] for r in trace['frames'][1:]])
    assert len(audio) == boundaries[-1]
    # The native sound begins in callback 318 and its filter tail ends in 339.
    # Frames 300..317 and 340..349 are silent, isolating this contact effect.
    assert not np.any(audio[boundaries[299]:boundaries[317]])
    assert not np.any(audio[boundaries[339]:boundaries[349]])
    start, end = int(boundaries[317]), int(boundaries[339])
    nonzero = np.flatnonzero(audio[start:end])
    start += int(nonzero[0])
    end = start + int(nonzero[-1] - nonzero[0]) + 1
    original = audio[start:end]
    channel_correlation = float(np.corrcoef(stereo[start:end].T)[0, 1])
    assert channel_correlation > 0.99, 'contact stereo difference needs a different conversion'
    # Fixed 129-tap Kaiser low-pass before exact 4:1 decimation. Keep the
    # native attack and decay; no synthetic fade or music subtraction.
    taps = np.sinc((np.arange(129) - 64) / 4) * np.kaiser(129, 8.6)
    taps /= taps.sum()
    filtered = np.convolve(original, taps, mode='same')[::4]
    values = np.rint(filtered / np.max(np.abs(filtered)) * 126).astype(np.int16)
    encoded = np.where(values >= 0, 128 + values, -values).astype(np.uint8).tobytes()
    assert 255 not in encoded
    bundle = bytearray(base + encoded + bytes((128, 255)))
    bundle.extend(bytes((128,)) * (-len(bundle) % 4096))
    assert len(bundle) == 16384
    voice = (ROOT / 'game/res/audio/city_cham.pcm').stat().st_size
    assert len(bundle) + voice <= 65536, 'PCM voice would exceed sample RAM'
    report = {
        'source': str(source), 'source_wav_sha256': hashlib.sha256((source / 'audio.wav').read_bytes()).hexdigest(),
        'source_state_sha256': trace['source_state_sha256'], 'core_sha256': trace['core_sha256'],
        'cue_sha256': trace['cue_sha256'], 'bios_sha256': trace['bios_sha256'],
        'source_contact_frame': 317, 'source_audio_first_frame': 318,
        'source_pcm_window': [start, end], 'source_rate': 44100,
        'native_onset_from_contact_ms': (start-int(boundaries[316]))*1000/44100,
        'conversion': 'mono 11025 Hz; 129-tap Kaiser beta 8.6 low-pass, decimation 4; normalized 7-bit sign-magnitude',
        'source_stereo_correlation': channel_correlation,
        'stereo_conversion': 'average of left and right; small channel differences are not retained',
        'id': 4, 'offset': BASE_SIZE, 'length': len(encoded), 'bank_bytes': len(bundle),
        'preserved_prefix_sha256': BASE_SHA256, 'bank_sha256': hashlib.sha256(bundle).hexdigest(),
        'conversion_waveform_correlation': float(np.corrcoef(original, np.interp(
            np.arange(len(original))/4, np.arange(len(values)), values))[0, 1]),
        'limits': 'One native player contact sound. Other effects keep their previous sources. Pitch clock and PCM filtering require target validation.',
    }
    return bytes(bundle), report


def header(length):
    return ('/* Generated by tools/pack_stg1a_native_audio.py; original four effects preserved. */\n'
            '#ifndef VALIS3_CITY_SFX_LENGTHS_H\n#define VALIS3_CITY_SFX_LENGTHS_H\n'
            'enum { CITY_SFX_COUNT = 5, CITY_SFX_BANKS = 4, CITY_SFX_BANK_BYTES = 4096 };\n'
            'static const unsigned short city_sfx_offsets[CITY_SFX_COUNT] = {0, 3328, 6656, 9472, 12288};\n'
            f'static const unsigned short city_sfx_lengths[CITY_SFX_COUNT] = {{3308, 3308, 2646, 2536, {length}}};\n'
            '#endif\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--emit-game-assets', action='store_true')
    args = parser.parse_args()
    bank, report = augment((ROOT / 'game/res/audio/city_sfx.bin').read_bytes(), args.source)
    packed = compress_bank(bank)
    report['compression'] = {'format': 'canonical Huffman of bytewise XOR delta',
                             'bytes': len(packed), 'sha256': hashlib.sha256(packed).hexdigest(),
                             'round_trip_exact': True}
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'city_sfx.bin').write_bytes(bank)
    (args.output / 'city_sfx_packed.bin').write_bytes(packed)
    (args.output / 'city_sfx_lengths.h').write_text(header(report['length']))
    (args.output / 'manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    if args.emit_game_assets:
        (ROOT / 'game/res/audio/city_sfx.bin').write_bytes(bank)
        (ROOT / 'game/res/audio/city_sfx_packed.bin').write_bytes(packed)
        (ROOT / 'game/src/city_sfx_lengths.h').write_text(header(report['length']))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
