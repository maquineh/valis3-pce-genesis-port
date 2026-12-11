#!/usr/bin/env python3
"""Capture and compare every PAL frame in the STG1A area-4 replay window."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import statistics
import struct
import sys

from PIL import Image, ImageDraw

import test_megacd_libretro as harness
from compare_stg1a_runtime_capture import comparison_mask, rgb_pixels
from test_stage1a_pal_handoff import BRAM, STG1A, latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


def compare_pair(source_path, target_path, trace_row, hud_bottom):
    source = Image.open(source_path).convert('RGB')
    target_full = Image.open(target_path).convert('RGB')
    if source.size != (256, 224):
        raise ValueError(f'PCE frame must be 256x224: {source_path} {source.size}')
    if target_full.size != (320, 240):
        raise ValueError(f'PAL frame must be 320x240: {target_path} {target_full.size}')
    target = target_full.crop((0, 0, 256, 224))
    mask = comparison_mask(256, 224, trace_row, hud_bottom)
    source_pixels = rgb_pixels(source)
    target_pixels = rgb_pixels(target)
    pairs = Counter((source_pixels[i], target_pixels[i])
                    for i, excluded in enumerate(mask) if not excluded)
    mapping = {}
    for (source_rgb, target_rgb), count in pairs.items():
        if source_rgb not in mapping or count > mapping[source_rgb][1]:
            mapping[source_rgb] = (target_rgb, count)

    compared = matched = 0
    mismatch_image = Image.new('RGB', source.size, (0, 0, 0))
    mismatch_pixels = mismatch_image.load()
    for i, excluded in enumerate(mask):
        x, y = i % 256, i // 256
        if excluded:
            mismatch_pixels[x, y] = (64, 64, 64)
            continue
        compared += 1
        if mapping[source_pixels[i]][0] == target_pixels[i]:
            matched += 1
        else:
            mismatch_pixels[x, y] = (255, 24, 160)
    return source, target, mismatch_image, compared, matched, sum(mask)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'bram', 'source-trace',
                 'pce-dir', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--frames', type=int, default=2631)
    parser.add_argument('--capture-start', type=int, default=2390)
    parser.add_argument('--capture-end', type=int, default=2630)
    parser.add_argument('--right-start', type=int, default=2478)
    parser.add_argument('--right-frames', type=int, default=122)
    parser.add_argument('--hud-bottom', type=int, default=45)
    parser.add_argument('--panel-step', type=int, default=30)
    args = parser.parse_args()

    if args.output.exists():
        parser.error(f'output already exists; choose a new folder: {args.output}')
    if args.capture_start < 0 or args.capture_end < args.capture_start:
        parser.error('invalid PAL capture range')
    if args.frames <= args.capture_end:
        parser.error('--frames must extend beyond --capture-end')
    if args.right_start + args.right_frames > args.frames:
        parser.error('RIGHT event must end within --frames')
    if args.panel_step < 1:
        parser.error('--panel-step must be positive')

    trace_doc = json.loads(args.source_trace.read_text(encoding='utf-8'))
    source_rows = {row['source_update']: row for row in trace_doc['traces']}
    args.output.mkdir(parents=True)
    pal_dir = args.output / 'pal_frames'
    pal_dir.mkdir()
    save_dir = args.output / 'save'
    save_dir.mkdir()

    fixture = bytearray(args.bram.read_bytes())
    checkpoint = latest_checkpoint(fixture)
    # STG1A, room 3, player checkpoint X=32/Y=208, then refresh its CRC.
    struct.pack_into('>BBHH', fixture, checkpoint + 4, STG1A, 1, 0x9820, 208)
    crc_offset = checkpoint + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, crc_offset,
                     crc16_ccitt(fixture[checkpoint:crc_offset]))
    (save_dir / BRAM).write_bytes(fixture)

    captures = []

    def after_frame(frame_number, video):
        if args.capture_start <= frame_number <= args.capture_end and video:
            path = pal_dir / f'frame_{frame_number:04d}.png'
            harness.write_png(path, video)
            captures.append(frame_number)

    events = [
        '600:start:4', '2230:down:4', '2270:start:4',
        f'{args.right_start}:right:{args.right_frames}',
    ]
    run_dir = args.output / 'run'
    sys.argv = [
        sys.argv[0], '--core', str(args.core), '--system', str(args.system),
        '--cue', str(args.cue), '--output', str(run_dir),
        '--save-dir', str(save_dir), '--frames', str(args.frames),
        '--script-only', '--no-audio-file', '--expect-video', 'pal',
    ]
    for event in events:
        sys.argv += ['--event', event]
    harness.CORE_OPTIONS['genesis_plus_gx_overscan'] = 'disabled'
    harness.main(after_frame=after_frame)

    expected_capture_frames = list(range(args.capture_start, args.capture_end + 1))
    if captures != expected_capture_frames:
        raise RuntimeError(
            f'captured {len(captures)} PAL frames; expected '
            f'{len(expected_capture_frames)} from {args.capture_start} '
            f'through {args.capture_end}')

    rows = []
    panels = []
    for frame_number in captures:
        source_update = 1 + ((frame_number - args.capture_start) * 6 // 5)
        if source_update not in source_rows:
            raise ValueError(f'PCE trace has no update {source_update}')
        source_path = args.pce_dir / f'frame_{source_update:04d}.png'
        target_path = pal_dir / f'frame_{frame_number:04d}.png'
        if not source_path.is_file():
            raise FileNotFoundError(f'missing PCE frame render: {source_path}')
        source, target, mismatch, compared, matched, masked = compare_pair(
            source_path, target_path, source_rows[source_update], args.hud_bottom)
        percent = 100 * matched / compared if compared else 0.0
        rows.append({
            'pal_frame': frame_number,
            'pce_update': source_update,
            'matching_pixels': matched,
            'compared_pixels': compared,
            'match_percent': round(percent, 4),
            'masked_pixels': masked,
            'source_sat_entries_masked': len(
                source_rows[source_update].get('source_sat', [])),
        })
        if ((frame_number - args.capture_start) % args.panel_step == 0 or
                frame_number == args.capture_end):
            panels.append((frame_number, source_update, source, target, mismatch))

    csv_path = args.output / 'comparison.csv'
    with csv_path.open('w', newline='', encoding='utf-8') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    row_height = 248
    panel_image = Image.new('RGB', (256 * 3, row_height * len(panels)),
                            (16, 16, 20))
    draw = ImageDraw.Draw(panel_image)
    for index, (pal_frame, source_update, source, target, mismatch) in enumerate(panels):
        top = index * row_height
        draw.text((4, top + 4),
                  f'PCE {source_update} / PAL {pal_frame}', fill='white')
        panel_image.paste(source, (0, top + 24))
        panel_image.paste(target, (256, top + 24))
        panel_image.paste(mismatch, (512, top + 24))
    panel_path = args.output / 'comparison-panel.png'
    panel_image.save(panel_path)

    percentages = [row['match_percent'] for row in rows]
    report = {
        'status': 'captured and compared',
        'scope': 'one PCE source update mapped to each PAL host frame',
        'source_state': trace_doc.get('source_state'),
        'source_input': trace_doc.get('input', {}),
        'target_input_events': events,
        'frame_alignment': (
            f'PCE update 1 at PAL frame {args.capture_start}; '
            'source_update = 1 + floor((pal_frame-capture_start)*6/5)'),
        'capture_frames': len(rows),
        'first_pal_frame': rows[0]['pal_frame'],
        'last_pal_frame': rows[-1]['pal_frame'],
        'unique_pce_updates': len({row['pce_update'] for row in rows}),
        'pce_dimensions': [256, 224],
        'pal_dimensions': [320, 240],
        'compared_dimensions': [256, 224],
        'hud_bottom_exclusive': args.hud_bottom,
        'source_sat_rectangles_masked': True,
        'rgb_normalization': (
            'per-frame most common same-coordinate Mega Drive RGB for each PCE RGB'),
        'match_percent': {
            'min': round(min(percentages), 4),
            'median': round(statistics.median(percentages), 4),
            'mean': round(statistics.fmean(percentages), 4),
            'max': round(max(percentages), 4),
        },
        'lowest_match_frames': sorted(rows, key=lambda row: row['match_percent'])[:10],
        'comparison_csv': str(csv_path),
        'comparison_panel': str(panel_path),
        'pal_frames_directory': str(pal_dir),
        'limitation': (
            'synthetic input from the static PCE stage state; RGB normalization '
            'measures scene alignment and does not verify VCE/CRAM color values'),
    }
    (args.output / 'report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
