"""Compare the isolated retail attack with the full-CD PCM output.

The two target captures use identical controller inputs except for attack;
subtracting them removes the common CDDA mix. Correlation is measured after
averaging both captures to mono at 11025 Hz. This measures one SFX only.
"""
import math
from pathlib import Path
import struct
import sys
import wave


def pcm16(path):
    data = Path(path).read_bytes()
    if len(data) % 4:
        raise ValueError(f'{path}: expected stereo 16-bit PCM')
    return struct.unpack(f'<{len(data)//2}h', data)


with wave.open(sys.argv[1], 'rb') as wav:
    if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (2, 2, 44100):
        raise ValueError('Expected the retail stereo 44100 Hz WAV')
    data = wav.readframes(wav.getnframes())
    source = struct.unpack(f'<{len(data)//2}h', data)
baseline, target = map(pcm16, sys.argv[2:4])
if len(baseline) != len(target):
    raise ValueError('Target captures differ in length')
delta = [b-a for a, b in zip(baseline, target)]


def mono_quarter(samples):
    frames = len(samples)//2
    return [sum(samples[2*(i+j)] + samples[2*(i+j)+1] for j in range(4))/8
            for i in range(0, frames-4, 4)]


reference = mono_quarter(source)[:7000]
output = mono_quarter(delta)
energy = sum(x*x for x in reference)
if not energy:
    raise ValueError('Retail attack capture is silent')
best = (-2.0, 0, 0.0)
for lag in range(-40, 151):
    begin = max(0, -lag)
    end = min(len(reference), len(output)-lag)
    left, right = reference[begin:end], output[begin+lag:end+lag]
    dot = sum(a*b for a,b in zip(left,right))
    output_energy = sum(b*b for b in right)
    reference_energy = sum(a*a for a in left)
    score = dot/math.sqrt(reference_energy*output_energy) if output_energy else 0
    if score > best[0]:
        best = (score, lag, dot/reference_energy)
correlation, lag, gain = best
if correlation < 0.75:
    raise SystemExit(f'Isolated target audio correlation {correlation:.3f} is too low')
print(f'Attack PCM correlation {correlation:.3f}, offset {lag/11025*1000:.2f} ms, relative gain {gain:.2f}.')
