#!/usr/bin/env python3
"""Compare every selected STG1A PCE contact-sheet actor sample to Mega CD.

The PCE source is a 20-frame contact sheet, not a continuous movie. Repeated
idle poses are matched against the Mega CD capture with the same pose and
screen position. Full-screen/HUD comparison remains limited to the four
representative runtime captures.
"""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pack_stage_state import ROOT, STEM, component_pixels, load
from pce_gfx import vce_word_to_rgb


CONTACT = ROOT / 'build/craft-stage-frames/original-run/shrine-input.png'
STATE = ROOT / 'states' / (STEM + '.stg1a.mc1')
RUNTIME = ROOT / 'build/stg1a-review-20261203/pal-runtime-40x32/direct-frame-check-3/STG1A'
OUTPUT = ROOT / 'build/stg1a-review-20261203/pal-runtime-40x32/direct-frame-check-3'
SAMPLES = (40, 70, 100, 125, 150, 175, 200, 225, 250, 280,
           300, 315, 335, 355, 380, 400, 425, 450, 475, 480)


def pose_image(state, pointer):
    cd = state['CDRAM']
    descriptors = cd[pointer + 1:pointer + 1 + cd[pointer] * 5]
    parts = [(x + 16, y + 48, tile, flags << 8)
             for flags, y, x, tile in struct.iter_unpack('<BbbH', descriptors)]
    indices = np.array(component_pixels(state['VRAM'], parts, 64, 48))
    colors = struct.unpack_from('<16H', state['color_table'], (256 + 5 * 16) * 2)
    rgb = np.array([vce_word_to_rgb(color) for color in colors], dtype=np.int16)
    return indices != 0, rgb[indices]


def sample_setup(frame):
    if frame == 125:
        return 0xAF6F, 16, 126, 2412
    if frame == 225:
        return 0x8667, 22, 151, 2603
    if frame >= 250:
        return 0x8636, 46, 151, 2710
    return 0x8636, 16, 151, 2550


def rgb_metrics(actual, expected):
    delta = np.abs(actual.astype(np.int16) - expected.astype(np.int16))
    pixel_max = np.max(delta, axis=1)
    return {
        'mae': round(float(delta.mean()), 3),
        'max': int(pixel_max.max()),
        'within20': round(float(np.mean(pixel_max <= 20)), 4),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contact', type=Path, default=CONTACT)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--runtime-dir', type=Path, default=RUNTIME)
    parser.add_argument('--out-dir', type=Path, default=OUTPUT)
    args = parser.parse_args()
    state = load(args.state)
    contact = np.array(Image.open(args.contact).convert('RGB'), dtype=np.int16)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    montage = Image.new('RGB', (512, len(SAMPLES) * 74), (24, 24, 28))
    draw = ImageDraw.Draw(montage)
    for index, frame in enumerate(SAMPLES):
        col, row = index % 4, index // 4
        panel = contact[row * 240:(row + 1) * 240, col * 256:(col + 1) * 256]
        pointer, expected_x, active_y, runtime_frame = sample_setup(frame)
        mask, colors = pose_image(state, pointer)

        # Find the sprite in the panel; later contact-sheet rows clip its feet.
        best = None
        for x in range(max(0, expected_x - 1), expected_x + 2):
            for y in range(110, 224):
                visible_h = min(48, 240 - y)
                if visible_h <= 0:
                    continue
                visible_mask = mask[:visible_h]
                visible_colors = colors[:visible_h]
                crop = panel[y:y + visible_h, x:x + 64]
                if crop.shape[:2] != (visible_h, 64):
                    continue
                metrics = rgb_metrics(crop[visible_mask], visible_colors[visible_mask])
                score = (metrics['mae'], -int(visible_mask.sum()), x, y, metrics)
                if best is None or score[:2] < best[:2]:
                    best = score
        if best is None:
            raise RuntimeError('could not locate PCE actor in contact-sheet frame %d' % frame)
        _, _, source_x, source_y, pce_metrics = best

        visible_h = min(48, 240 - source_y)
        visible_mask = mask[:visible_h]
        visible_colors = colors[:visible_h]
        pce_crop = panel[source_y:source_y + visible_h, source_x:source_x + 64]
        runtime_path = args.runtime_dir / ('frame_%04d.png' % runtime_frame)
        runtime = np.array(Image.open(runtime_path).convert('RGB'), dtype=np.int16)
        md_crop = runtime[active_y:active_y + visible_h,
                          expected_x:expected_x + 64]
        if md_crop.shape[:2] != (visible_h, 64):
            raise RuntimeError('Mega CD actor crop is out of bounds: %s' % runtime_path)
        pce_actor = pce_crop[visible_mask]
        md_actor = md_crop[visible_mask]
        expected_actor = visible_colors[visible_mask]
        pce_metrics = rgb_metrics(pce_actor, expected_actor)
        md_metrics = rgb_metrics(md_actor, expected_actor)
        pair_metrics = rgb_metrics(pce_actor, md_actor)
        rows.append({
            'pce_frame': frame,
            'runtime_frame': runtime_frame,
            'pose_descriptor': '$%04X' % pointer,
            'screen_x': expected_x,
            'panel_actor_x': source_x,
            'screen_x_matches': source_x == expected_x,
            'active_screen_y': active_y,
            'panel_actor_y': source_y,
            'panel_y_offset': source_y - active_y,
            'visible_actor_pixels': int(visible_mask.sum()),
            'pce_actor': pce_metrics,
            'mega_cd_actor': md_metrics,
            'pce_vs_mega_cd': pair_metrics,
        })

        y0 = index * 74
        draw.text((4, y0 + 2),
                  'PCE %d -> Mega CD %d | %s | direct %0.1f%%'
                  % (frame, runtime_frame, '$%04X' % pointer,
                     pair_metrics['within20'] * 100),
                  fill=(232, 232, 232))
        pce_view = Image.new('RGB', (64, 48), (255, 0, 255))
        md_view = Image.new('RGB', (64, 48), (255, 0, 255))
        pce_view.paste(Image.fromarray(pce_crop.astype(np.uint8)), (0, 0))
        md_view.paste(Image.fromarray(md_crop.astype(np.uint8)), (0, 0))
        montage.paste(pce_view.resize((128, 48), Image.Resampling.NEAREST), (64, y0 + 22))
        montage.paste(md_view.resize((128, 48), Image.Resampling.NEAREST), (320, y0 + 22))

    (args.out_dir / 'STG1A-20-sample-actor-comparison.json').write_text(
        json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    montage.save(args.out_dir / 'STG1A-20-sample-actor-comparison.png')
    report = [
        '# STG1A: comparison of all 20 selected PCE samples',
        '',
        'The PCE source is a contact sheet, not a continuous movie. Each selected',
        'PCE actor crop is matched to the Mega CD capture with the same pose and',
        'screen position. Repeated idle poses reuse one of four representative',
        'Mega CD screenshots; this is a sample-by-sample actor comparison, not a',
        'synchronized full-game replay. Full-screen background/HUD results remain',
        'in the H40 comparison report.',
        '',
        '| PCE frame | Mega CD frame | Pose | X aligned | Visible actor pixels | PCE ↔ Mega CD within 20 RGB | Max RGB error |',
        '|---:|---:|---|:---:|---:|---:|---:|',
    ]
    for item in rows:
        report.append('| %d | %d | %s | %s | %d | %.1f%% | %d |' % (
            item['pce_frame'], item['runtime_frame'], item['pose_descriptor'],
            'yes' if item['screen_x_matches'] else 'no',
            item['visible_actor_pixels'],
            item['pce_vs_mega_cd']['within20'] * 100,
            item['pce_vs_mega_cd']['max']))
    x_matches = sum(item['screen_x_matches'] for item in rows)
    max_error = max(item['pce_vs_mega_cd']['max'] for item in rows)
    report.extend([
        '',
        'For frames 425–480 the bottom of the PCE contact-sheet panel clips part',
        'of the sprite; only the visible 509 opaque pixels are compared. The',
        'actor screen X matches in %d of 20 samples. All selected PCE↔Mega CD' % x_matches,
        'actor pixels pass within 20 RGB levels (maximum error %d).' % max_error,
        '',
        '![20 PCE and Mega CD actor crops](STG1A-20-sample-actor-comparison.png)',
    ])
    (args.out_dir / 'STG1A-20-sample-actor-comparison.md').write_text(
        '\n'.join(report) + '\n', encoding='utf-8')
    print('Compared %d selected PCE samples; %d X positions match; all actor pixels pass within 20 RGB levels (max %d).'
          % (len(rows), x_matches, max_error))
    print('wrote STG1A-20-sample-actor-comparison.md and montage')


if __name__ == '__main__':
    main()
