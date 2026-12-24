#!/usr/bin/env python3
"""Check PCM preload, retrigger and captured audio for the STG1A contact route.

The default checks the legacy campaign samples. With --native-source and
--native-assets, also checks native player damage waveform and onset timing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {'hit': (6656, 2646), 'pickup': (9472, 2536)}
PCM_RATE = (12500000 / 384) * 694 / 2048


def match_sample(signal, template):
    centered = template - template.mean()
    count = len(centered)
    corr = np.correlate(signal, centered, mode='valid')
    sums = np.concatenate(([0.0], np.cumsum(signal)))
    squares = np.concatenate(([0.0], np.cumsum(signal ** 2)))
    energy = squares[count:] - squares[:-count] - (sums[count:] - sums[:-count]) ** 2 / count
    denominator = np.sqrt(np.maximum(energy, 0) * np.dot(centered, centered))
    scores = np.divide(corr, denominator, out=np.zeros_like(corr), where=denominator > 0)
    best = int(scores.argmax())
    return float(scores[best]), best


def gx_highpass(signal):
    """GX blip_buf.c uses bass_shift=9: fixed DC rejection, not a fitted EQ.

    The PCE recording already contains its source filter. Playing that PCM
    through the RF5C adds GX's documented high-pass stage a second time.
    Keep the raw correlation in the report as a separate conversion limit.
    """
    result = np.empty(len(signal))
    integrator = 0.0
    for index, value in enumerate(signal):
        result[index] = value - integrator
        integrator += result[index] / 512
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--native-source', type=Path)
    parser.add_argument('--native-assets', type=Path)
    args = parser.parse_args()
    if bool(args.native_source) != bool(args.native_assets):
        parser.error('--native-source and --native-assets must be supplied together')
    trace = json.loads((args.target / 'trace.json').read_text())
    rows = trace['frames']
    assert all('audio' in row for row in rows), 'capture requires --audio'
    with wave.open(str(args.target / 'audio.wav')) as wav:
        assert wav.getsampwidth() == 2 and wav.getnchannels() == 2
        rate, count = wav.getframerate(), wav.getnframes()
        audio = np.frombuffer(wav.readframes(count), dtype='<i2').reshape(-1, 2).astype(float).mean(axis=1)
    # GX emits a fractional number of samples per frame. The full-run average
    # locates a search window; correlation finds the actual subframe onset.
    samples_per_frame = count / (rows[-1]['frame'] + 1)
    bank_path = args.native_assets / 'city_sfx.bin' if args.native_assets else ROOT / 'game/res/audio/city_sfx.bin'
    bank_bytes = bank_path.read_bytes()
    bank = np.frombuffer(bank_bytes, dtype=np.uint8).astype(float)
    bank = np.where(bank >= 128, bank - 128, -bank)
    errors, events = [], []
    native = None
    samples = dict(SAMPLES)
    if args.native_source:
        native = json.loads((args.native_assets / 'manifest.json').read_text())
        assert trace['core_sha256'] == '811fcdbc897fe48abfe3c0487ae5256210b7d51b5bdc78b48b269cc61becf537', 'filter reference needs the verified GX core'
        assert hashlib.sha256(bank_bytes).hexdigest() == native['bank_sha256']
        assert hashlib.sha256((args.native_source / 'audio.wav').read_bytes()).hexdigest() == native['source_wav_sha256']
        source_trace = json.loads((args.native_source / 'trace.json').read_text())
        assert source_trace['cdda_volume'] == 0
        with wave.open(str(args.native_source / 'audio.wav')) as wav:
            assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (rate, 2, 2)
            source_audio = np.frombuffer(wav.readframes(wav.getnframes()), '<i2').reshape(-1, 2).mean(axis=1)
        boundaries = np.cumsum([0] + [r['audio_samples'] for r in source_trace['frames'][1:]])
        samples['hit'] = (native['offset'], native['length'])
    moving = [row for row in rows if row['frame'] >= trace.get('route_start', 2527)]
    preloaded = all(row['audio']['samples_loaded'] for row in moving)
    if native:
        from capture_stg1a_damage_target import gx_audio_state
        snapshot = sorted(args.target.glob('state_*.bin'))[0]
        if not gx_audio_state(snapshot.read_bytes(), bank_bytes)['samples_loaded']:
            preloaded = False
    if not preloaded:
        errors.append('PCM bank was not ready before the route started')
    hit_number = 0
    for index, (previous, row) in enumerate(zip(rows, rows[1:]), 1):
        kind = 'hit' if row['hp'] < previous['hp'] else (
            'pickup' if row['collected'] != previous['collected'] else None)
        if kind is None:
            continue
        start, length = samples[kind]
        sound_row = rows[index + 1] if native and kind == 'hit' else row
        channel = sound_row['audio']['channels'][1]
        address = channel['address_q11'] / 2048
        restarted = (channel['start_q11'] == start * 2048 and
                     channel['loop'] == start + length and channel['pitch'] == 694 and
                     start <= address < start + 200 and sound_row['audio']['active_channels'] & 2 != 0)
        duration = round(rate * 0.16)
        template = np.interp(np.arange(duration) * PCM_RATE / rate,
                             np.arange(length), bank[start:start + length])
        center = previous.get('audio_samples_end', row['frame'] * samples_per_frame)
        begin = max(0, round(center - samples_per_frame * 2))
        end = min(count, round(center + samples_per_frame * 3) + duration)
        correlation, at = match_sample(audio[begin:end], template)
        clip = audio[begin + at:begin + at + duration]
        rms = float(np.sqrt(np.mean(clip ** 2)))
        events.append({'kind': kind, 'frame': row['frame'], 'hp': row['hp'],
                       'pcm_check_frame': sound_row['frame'],
                       'address': address, 'start': channel['start_q11'] / 2048,
                       'loop': channel['loop'], 'restarted': restarted,
                       'correlation': correlation, 'rms': rms,
                       'onset_from_frame_ms': (begin + at - center) * 1000 / rate})
        if native and kind == 'hit':
            source_contact = (317, 407)[hit_number]
            hit_number += 1
            source_begin = int(boundaries[source_contact - 1])
            source_end = int(boundaries[source_contact + 30])
            onset = int(np.flatnonzero(source_audio[source_begin:source_end])[0])
            native_template = source_audio[source_begin+onset:source_begin+onset+duration]
            native_correlation, native_at = match_sample(audio[begin:end], native_template)
            pcm_correlation, pcm_at = match_sample(audio[begin:end], gx_highpass(native_template))
            target_onset = (begin + native_at - center) * 1000 / rate
            source_onset = onset * 1000 / rate
            events[-1].update(source_contact=source_contact, native_correlation=native_correlation,
                              native_pcm_reference_correlation=pcm_correlation,
                              native_pcm_filter='GX blip_buf.c bass_shift=9 (1/512 DC rejection)',
                              native_onset_ms=source_onset, target_native_onset_ms=target_onset,
                              onset_error_ms=target_onset-source_onset)
            if pcm_correlation < 0.90 or abs(target_onset-source_onset) > 2.0:
                errors.append(f'hit frame {row["frame"]}: native waveform or onset differs')
        if not restarted:
            errors.append(f'{kind} frame {row["frame"]}: PCM address did not restart in its sample')
        if correlation < 0.85 or rms < 100:
            errors.append(f'{kind} frame {row["frame"]}: recorded effect differs or is silent')
    if sum(event['kind'] == 'hit' for event in events) != 2:
        errors.append('expected two audible contact effects')
    if trace['pickup_present'] and sum(event['kind'] == 'pickup' for event in events) != 1:
        errors.append('expected one audible pickup effect')
    result = {'scope': __doc__, 'core_sha256': trace['core_sha256'],
              'preloaded': preloaded, 'events': events, 'errors': errors}
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    assert not errors, errors


if __name__ == '__main__':
    main()
