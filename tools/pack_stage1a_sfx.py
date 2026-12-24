"""Create a Sega CD PCM sample from a controlled retail attack capture."""
import hashlib
import json
from pathlib import Path
import struct
import wave

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    path = ROOT / 'build/pce_parity/input' / name / 'audio.wav'
    with wave.open(str(path), 'rb') as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (2, 2, 44100):
            raise ValueError(f'{path}: expected stereo 16-bit 44100 Hz capture')
        pcm = wav.readframes(wav.getnframes())
    return struct.unpack(f'<{len(pcm)//2}h', pcm)


def generate(out):
    idle, attack = read('sfx-idle'), read('sfx-attack')
    if len(idle) != len(attack):
        raise ValueError('Source and control have different audio lengths')
    # Subtract the identically loaded, neutral-input capture. CDDA is muted
    # in both source runs. The sub-CPU begins playback on the next frame, so
    # trim only the source's leading silence to account for that latency.
    delta = [attack[i] - idle[i] for i in range(len(attack))]
    nonzero = [i//2 for i, sample in enumerate(delta) if sample]
    if not nonzero:
        raise ValueError('Retail attack produced no isolated audio')
    end = max(nonzero) + 1
    start = min(nonzero) // 4 * 4
    # Four stereo frames -> one mono sample at 11025 Hz, using a box filter.
    mono = [sum(delta[2*j] + delta[2*j+1] for j in range(i, min(i+4, end))) //
            (2 * (min(i+4, end)-i)) for i in range(start, end, 4)]
    peak = max(abs(s) for s in mono)
    if not peak:
        raise ValueError('Downsampling lost the isolated effect')
    # RF5C164 PCM is sign/magnitude. $FF marks a loop; reserve a silent
    # sample immediately before it and use that address as the loop point.
    packed = bytearray((min(126, (abs(s)*126 + peak//2)//peak) | (0x80 if s > 0 else 0))
                       for s in mono)
    loop = len(packed)
    packed.extend((0, 255))
    if len(packed) > 8192 or 255 in packed[:-1]:
        raise ValueError('Isolated attack exceeds the reserved PCM RAM')
    (out / 'stg1a_attack_sfx.bin').write_bytes(packed)
    report = {'source_state': 'room3-entry/frame-0030.state.gz', 'source_effect_id': 0,
              'dispatch_cpu': 'track 2 sector 32, bank $80/$81, $7C3C',
              'source_rate': 44100, 'target_rate': 11025, 'source_first_sample': min(nonzero),
              'source_last_sample': max(nonzero), 'trimmed_source_silence': start, 'source_peak': peak,
              'target_samples': loop, 'loop_sample': loop,
              'target_sha256': hashlib.sha256(packed).hexdigest(),
              'source_wav_sha256': hashlib.sha256((ROOT/'build/pce_parity/input/sfx-attack/audio.wav').read_bytes()).hexdigest(),
              'control_wav_sha256': hashlib.sha256((ROOT/'build/pce_parity/input/sfx-idle/audio.wav').read_bytes()).hexdigest()}
    (out / 'stg1a_attack_sfx.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    print(json.dumps(generate(ROOT / 'build/sgdk_scenes'), indent=2))
