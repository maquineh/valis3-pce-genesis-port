#!/usr/bin/env python3
"""Check PCM preload, retrigger and captured audio for the STG1A contact route.

Compares output with the existing converted campaign samples. This does not
establish native PCE sound identity or timing; the campaign bank mixes sources.
"""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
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
    bank = np.frombuffer((ROOT / 'game/res/audio/city_sfx.bin').read_bytes(), dtype=np.uint8).astype(float)
    bank = np.where(bank >= 128, bank - 128, -bank)
    errors, events = [], []
    moving = [row for row in rows if row['frame'] >= 2527]
    preloaded = all(row['audio']['samples_loaded'] for row in moving)
    if not preloaded:
        errors.append('PCM bank was not ready before the route started')
    for previous, row in zip(rows, rows[1:]):
        kind = 'hit' if row['hp'] < previous['hp'] else (
            'pickup' if row['collected'] != previous['collected'] else None)
        if kind is None:
            continue
        start, length = SAMPLES[kind]
        channel = row['audio']['channels'][1]
        address = channel['address_q11'] / 2048
        restarted = (channel['start_q11'] == start * 2048 and
                     channel['loop'] == start + length and channel['pitch'] == 694 and
                     start <= address < start + 200 and row['audio']['active_channels'] & 2 != 0)
        duration = round(rate * 0.16)
        template = np.interp(np.arange(duration) * PCM_RATE / rate,
                             np.arange(length), bank[start:start + length])
        center = row['frame'] * samples_per_frame
        begin = max(0, round(center - samples_per_frame * 2))
        end = min(count, round(center + samples_per_frame * 3) + duration)
        correlation, at = match_sample(audio[begin:end], template)
        clip = audio[begin + at:begin + at + duration]
        rms = float(np.sqrt(np.mean(clip ** 2)))
        events.append({'kind': kind, 'frame': row['frame'], 'hp': row['hp'],
                       'address': address, 'start': channel['start_q11'] / 2048,
                       'loop': channel['loop'], 'restarted': restarted,
                       'correlation': correlation, 'rms': rms,
                       'onset_from_frame_ms': (begin + at - center) * 1000 / rate})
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
