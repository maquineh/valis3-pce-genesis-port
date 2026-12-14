#!/usr/bin/env python3
"""Compare the TIME digits of aligned native and Mega CD room-2 captures."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from compare_stg1a_room2_live import target_rgb3
from compare_stg1a_room2_samples import movie_png_frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movie', type=Path, required=True)
    parser.add_argument('--runtime-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--samples', required=True,
                        help='comma-separated source UPDATE:Mednafen FRAME pairs')
    args = parser.parse_args()
    samples = [tuple(map(int, pair.split(':'))) for pair in args.samples.split(',')]
    rows = json.loads(args.runtime_report.read_text(encoding='utf-8'))['frames']
    native = movie_png_frames(args.movie, {frame for _, frame in samples})
    args.output.mkdir(parents=True, exist_ok=False)
    report = []
    panel = Image.new('RGB', (480, 64 * len(samples)), (20, 20, 20))
    draw = ImageDraw.Draw(panel)
    for index, (update, frame) in enumerate(samples):
        row = next(row for row in rows if row['tick'] == update + 1)
        source = native[frame].crop((216, 32, 240, 40))
        target = Image.open(row['image']).convert('RGB').crop((216, 33, 240, 41))
        matched = 0
        for y in range(8):
            for x in range(24):
                expected = tuple(c // 36 for c in source.getpixel((x, y)))
                matched += expected == target_rgb3(target.getpixel((x, y)))
        report.append({'source_update': update, 'native_frame': frame,
                       'target_frame': row['frame'], 'matching_pixels': matched,
                       'compared_pixels': 24 * 8})
        draw.text((4, index * 64 + 4), f'update {update}', fill='white')
        draw.text((120, index * 64 + 4), 'Mednafen', fill='white')
        draw.text((300, index * 64 + 4), 'Mega CD', fill='white')
        panel.paste(source.resize((144, 48), Image.Resampling.NEAREST), (120, index * 64 + 16))
        panel.paste(target.resize((144, 48), Image.Resampling.NEAREST), (300, index * 64 + 16))
        print(f'update {update}: TIME {matched}/{24 * 8} pixels')
    panel.save(args.output / 'time-comparison.png')
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    if any(row['matching_pixels'] != row['compared_pixels'] for row in report):
        raise AssertionError('TIME digits differ from the native frame')


if __name__ == '__main__':
    main()
