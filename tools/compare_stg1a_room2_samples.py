#!/usr/bin/env python3
"""Compare selected Mednafen movie frames with captured room-2 replay ticks.

Each UPDATE:FRAME pair must also match the independently captured Mednafen SAT,
which avoids assuming that the native movie and synthetic trace advance at the
same rate during dialogue or other pauses.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import struct

from PIL import Image, ImageDraw

from compare_stg1a_room2_live import (
    background_comparison, background_mask, source_rgb3, sprite_pixels, target_rgb3,
)


def movie_png_frames(path, wanted):
    data = path.read_bytes()
    magic = b'\x89PNG\r\n\x1a\n'
    result, offset, frame = {}, 0, 0
    while frame <= max(wanted):
        start = data.find(magic, offset)
        if start < 0:
            raise ValueError(f'Mednafen movie has no frame {frame}')
        end = start + len(magic)
        while end + 12 <= len(data):
            size = struct.unpack_from('>I', data, end)[0]
            kind = data[end + 4:end + 8]
            end += size + 12
            if kind == b'IEND':
                break
        else:
            raise ValueError('truncated PNG in Mednafen movie')
        if frame in wanted:
            result[frame] = Image.open(BytesIO(data[start:end])).convert('RGB').resize(
                (256, 232), Image.Resampling.NEAREST)
        offset = end
        frame += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('movie', 'observer', 'trace', 'runtime-report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--samples', required=True,
                        help='comma-separated source UPDATE:Mednafen FRAME pairs')
    parser.add_argument('--require-exact', action='store_true')
    parser.add_argument('--panels', action='store_true',
                        help='save native/target/difference images for each sample')
    parser.add_argument('--sprite-vram-snapshots', type=Path,
                        help='source frame_NNNN.vram dumps for actor pixel checks')
    parser.add_argument('--require-actors-exact', action='store_true',
                        help='require the actor raster to match both native and target images')
    args = parser.parse_args()
    samples = [tuple(map(int, pair.split(':'))) for pair in args.samples.split(',')]
    if any(len(pair) != 2 for pair in samples):
        raise ValueError('every sample must be UPDATE:FRAME')
    trace = json.loads(args.trace.read_text(encoding='utf-8'))['traces']
    runtime = json.loads(args.runtime_report.read_text(encoding='utf-8'))['frames']
    observer = args.observer.read_bytes()
    snapshots = {}
    if args.sprite_vram_snapshots:
        snapshots = {int(path.stem.split('_')[-1]): path
                     for path in args.sprite_vram_snapshots.glob('frame_*.vram')}
        if not snapshots:
            raise ValueError('no source VRAM snapshots found')
    elif args.require_actors_exact:
        parser.error('--require-actors-exact needs --sprite-vram-snapshots')
    images = movie_png_frames(args.movie, {frame for _, frame in samples})
    args.output.mkdir(parents=True, exist_ok=False)
    results = []
    for update, frame in samples:
        offset = (frame - 600) * 1540
        if offset < 0 or offset + 1540 > len(observer):
            raise ValueError(f'frame {frame} is outside the Mednafen observer capture')
        recorded_frame = struct.unpack_from('<I', observer, offset)[0]
        if recorded_frame != frame:
            raise ValueError(f'observer frame mismatch: {recorded_frame} != {frame}')
        words = struct.unpack_from('<256H', observer, offset + 4)
        native_sat = {tuple(words[i:i + 4]) for i in range(0, 256, 4)}
        source_sat = {(s['y_raw'], s['x_raw'], s['pattern'], s['attributes'])
                      for s in trace[update]['source_sat']}
        if not source_sat or not source_sat.issubset(native_sat):
            raise AssertionError(f'source SAT does not match native frame {frame}')
        row = next(row for row in runtime if row['tick'] == update + 1)
        original = images[frame]
        original.save(args.output / f'mednafen_{frame:04d}.png')
        aligned = Image.new('RGB', (256, 224))
        aligned.paste(original, (0, 1))
        target = Image.open(row['image']).convert('RGB')
        metrics = background_comparison(aligned, target, trace[update], row['sprites'],
                                        min_y=49, exact_rgb3=True)
        result = {'update': update, 'native_frame': frame,
                  'native_sat_entries_matched': len(source_sat),
                  'target_frame': row['frame'], **metrics}
        if args.panels:
            target_crop = target.crop((0, 0, 256, 224))
            mask = background_mask(trace[update], row['sprites'], 49)
            diff = Image.new('RGB', (256, 224), 'black')
            for y in range(224):
                for x in range(256):
                    if mask[y * 256 + x]:
                        diff.putpixel((x, y), (70, 70, 70))
                    elif (tuple(c // 36 for c in aligned.getpixel((x, y))) !=
                          target_rgb3(target_crop.getpixel((x, y)))):
                        diff.putpixel((x, y), (255, 0, 144))
            panel = Image.new('RGB', (768, 248), (18, 18, 18))
            draw = ImageDraw.Draw(panel)
            for column, (label, image) in enumerate((('Mednafen', aligned),
                    ('Mega CD', target_crop), ('Diferencas; cinza = excluido', diff))):
                draw.text((column * 256 + 4, 5), label, fill='white')
                panel.paste(image, (column * 256, 24))
            panel_path = args.output / f'update_{update:04d}.png'
            panel.save(panel_path)
            result['comparison_image'] = str(panel_path)
        if snapshots:
            eligible = [tick for tick in snapshots if tick <= update]
            if not eligible:
                raise ValueError(f'no source VRAM snapshot before update {update}')
            snapshot = max(eligible)
            colors = struct.unpack_from('<512H', observer, offset + 4 + 512)
            opaque = sprite_pixels(words, snapshots[snapshot].read_bytes(), colors, range(64))
            native_matches = target_matches = 0
            for (x, y), color in opaque.items():
                expected = source_rgb3(color)
                native_matches += original.getpixel((x, y - 1)) == tuple(c * 36 for c in expected)
                target_matches += target_rgb3(target.getpixel((x, y))) == expected
            result['actors'] = {'source_vram_snapshot': snapshot,
                                'native_matching_pixels': native_matches,
                                'target_matching_pixels': target_matches,
                                'compared_pixels': len(opaque)}
            print(f'  actors: native {native_matches}/{len(opaque)}, '
                  f'target {target_matches}/{len(opaque)}')
        results.append(result)
        print(f"update {update}, native {frame}: "
              f"{metrics['matching_pixels']}/{metrics['compared_pixels']} background pixels")
    (args.output / 'report.json').write_text(json.dumps(results, indent=2) + '\n',
                                             encoding='utf-8')
    if args.require_exact and any(row['matching_pixels'] != row['compared_pixels']
                                  for row in results):
        raise AssertionError('one or more native backgrounds differ')
    if args.require_actors_exact and any(
            not row['actors']['compared_pixels'] or
            row['actors']['native_matching_pixels'] != row['actors']['compared_pixels'] or
            row['actors']['target_matching_pixels'] != row['actors']['compared_pixels']
            for row in results):
        raise AssertionError('one or more actor rasters differ')


if __name__ == '__main__':
    main()
