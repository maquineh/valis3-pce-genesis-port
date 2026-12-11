#!/usr/bin/env python3
"""Pack original indexed PNG artwork into Mega Drive tiles and a pose table."""

import argparse
import json
import struct
from collections import Counter
from pathlib import Path

from PIL import Image

from pack_stage_state import pack_sprite


def pack(manifest, tile_base, tile_limit, mode):
    if not 0 <= tile_base < tile_limit <= 2048:
        raise ValueError('expected 0 <= tile base < tile limit <= 2048')

    frames = json.loads(manifest.read_text(encoding='utf-8'))['frames']
    if not 1 <= len(frames) <= 256:
        raise ValueError('expected 1 to 256 frames for the 8-bit pose ID')

    frame_limit, line_limit, dot_limit = (64, 16, 256) if mode == 'h32' else (80, 20, 320)
    tiles = bytearray()
    offsets = []
    records = bytearray()
    blocks = {}

    for frame in frames:
        path = manifest.parent / frame['image']
        anchor_x, anchor_y = frame['anchor']
        palette = frame['palette']
        priority = frame.get('priority', True)
        if type(palette) is not int or not 0 <= palette < 4 or type(priority) is not bool:
            raise ValueError(f'{path}: expected a palette line from 0 to 3 and a boolean priority')

        parts = []
        line_parts = Counter()
        line_dots = Counter()
        with Image.open(path) as image:
            if image.format != 'PNG' or image.mode != 'P' or image.getextrema()[1] > 15:
                raise ValueError(f'{path}: expected an indexed PNG with indices 0–15')
            alpha = image.info.get('transparency', 0)
            if isinstance(alpha, bytes):
                alpha = 0 if alpha[:1] == b'\x00' and all(a == 255 for a in alpha[1:]) else -1
            if alpha != 0:
                raise ValueError(f'{path}: only index 0 may be transparent')

            padded_width = (image.width + 7) // 8 * 8
            padded_height = (image.height + 7) // 8 * 8
            for top in range(0, padded_height, 32):
                height = min(32, padded_height - top)
                for left in range(0, padded_width, 32):
                    width = min(32, padded_width - left)
                    piece = image.crop((left, top, left + width, top + height))
                    if piece.getextrema()[1] == 0:
                        continue
                    pixels = piece.tobytes()
                    rows = [pixels[y:y + width] for y in range(0, len(pixels), width)]
                    block = bytes(pack_sprite(rows))
                    if block not in blocks:
                        tile = tile_base + len(tiles) // 32
                        if tile + len(block) // 32 > tile_limit:
                            raise ValueError(f'{path}: sprite tiles exceed the reserved VRAM range')
                        blocks[block] = tile
                        tiles.extend(block)

                    x, y = left - anchor_x, top - anchor_y
                    attr = blocks[block] | (palette << 13) | (priority << 15)
                    shape = ((width // 8 - 1) << 2) | (height // 8 - 1)
                    parts.append(struct.pack('>hhHH', x, y, attr, shape))
                    for line in range(y, y + height):
                        line_parts[line] += 1
                        line_dots[line] += width

        if (len(parts) > frame_limit or max(line_parts.values(), default=0) > line_limit
                or max(line_dots.values(), default=0) > dot_limit):
            raise ValueError(f'{path}: pose exceeds {mode.upper()} sprite limits')

        offset = len(frames) * 2 + len(records)
        if offset > 0xffff:
            raise ValueError(f'{path}: pose table offset exceeds 16 bits')
        offsets.append(offset)
        records.extend(struct.pack('>H', len(parts)))
        records.extend(b''.join(parts))

    return tiles, struct.pack(f'>{len(offsets)}H', *offsets) + records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path, help='new directory for tiles.bin and poses.bin')
    parser.add_argument('--tile-base', required=True, type=lambda value: int(value, 0))
    parser.add_argument('--tile-limit', required=True, type=lambda value: int(value, 0),
                        help='first reserved tile index after the available interval')
    parser.add_argument('--mode', required=True, choices=('h32', 'h40'))
    args = parser.parse_args()

    try:
        tiles, poses = pack(args.manifest, args.tile_base, args.tile_limit, args.mode)
        args.output.mkdir(parents=True)
        (args.output / 'tiles.bin').write_bytes(tiles)
        (args.output / 'poses.bin').write_bytes(poses)
    except (KeyError, OSError, ValueError, TypeError, struct.error) as error:
        parser.error(str(error))
    print(f'{len(tiles) // 32} tiles, {len(poses)} bytes of pose data')


if __name__ == '__main__':
    main()
