#!/usr/bin/env python3
"""Extract art and animation-table references for STG1A runtime objects.

The output is an evidence atlas, not a semantic classification of the
objects. It reads scripted event records and runtime-observed object types,
preserving original PCE palette indices in the PNG alpha channel / tile data.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from pce_state import decompress, parse
from pce_gfx import vce_word_to_rgb
from render_pce_state import decode_sprite, sprite_size, word
from pack_stage_state import pack_sprite

STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
# Keep the room-1 scripted object first so palette allocation can preserve its
# existing mapping before adding the Type 16 object observed in the full loop.
OBJECT_TYPES = (17, 16, 18, 22, 19, 20)
# The full $42D8 frame trace switches Type 17 to animation $2D at source
# update 87, with Type 16's position copied into the object slot.
# The room-2 frame trace switches Type 19 from animation $1E to $22 at
# source update 700 and uses its frame 72 during the later loop.
EXTRA_ANIMATIONS = {17: (45,), 19: (34,)}
RECORD_BASE = 0xA09C
RECORD_SIZE = 19
ANIM_TABLE = 0xA744
FRAME_TABLE = 0xA7E4


def animation_sequence(cdram, animation):
    pointer = word(cdram, ANIM_TABLE + animation * 2)
    if not 0xA000 <= pointer < len(cdram):
        raise ValueError(f'animation {animation:02X} pointer {pointer:04X} is invalid')
    count = cdram[pointer]
    if not 0 < count <= 32:
        raise ValueError(f'animation {animation:02X} count {count} is invalid')
    # The original update routine walks duration/frame pairs from the end.
    sequence = [(cdram[pointer + i * 2], cdram[pointer + i * 2 - 1])
                for i in range(count, 0, -1)]
    return pointer, sequence


def decode_frame(cdram, vram, frame, palette):
    pointer = word(cdram, FRAME_TABLE + frame * 2)
    if not 0xA000 <= pointer < len(cdram):
        raise ValueError(f'frame {frame:02X} pointer {pointer:04X} is invalid')
    count = cdram[pointer]
    if not 0 < count <= 16:
        raise ValueError(f'frame {frame:02X} component count {count} is invalid')

    # PCE SAT component offsets are relative to an object anchor. Size the
    # scratch canvas from the descriptor so frames whose parts rise more than
    # 64 pixels above the anchor are not silently clipped.
    descriptors = []
    for part in range(count):
        flags, y, x, pattern = struct.unpack_from('<BbbH', cdram,
                                                  pointer + 1 + part * 5)
        sprite_width, sprite_height, _ = sprite_size(flags << 8)
        rows = decode_sprite(vram, pattern, flags << 8)
        if len(rows) != sprite_height or len(rows[0]) != sprite_width:
            raise ValueError('decoded sprite dimensions disagree with SAT flags')
        descriptors.append((flags, y, x, pattern, sprite_width, sprite_height,
                            rows))
    min_x = min(item[2] for item in descriptors)
    min_y = min(item[1] for item in descriptors)
    max_x = max(item[2] + item[4] for item in descriptors)
    max_y = max(item[1] + item[5] for item in descriptors)
    anchor_x, anchor_y = max(0, -min_x), max(0, -min_y)
    width = max(8, (anchor_x + max_x + 7) // 8 * 8)
    height = max(8, (anchor_y + max_y + 7) // 8 * 8)
    indexed = [[0] * width for _ in range(height)]
    parts = []
    for flags, y, x, pattern, sprite_width, sprite_height, rows in descriptors:
        left, top = x + anchor_x, y + anchor_y
        if left < 0 or top < 0 or left + sprite_width > width or top + sprite_height > height:
            raise ValueError(f'frame {frame:02X} component falls outside atlas canvas')
        parts.append({'flags': flags, 'x': x, 'y': y, 'pattern': pattern,
                      'width': sprite_width, 'height': sprite_height})
        for dy, row in enumerate(rows):
            # The PCE 32-pixel pattern's 8-pixel cells are interleaved; this
            # is the same reorder used by the already pixel-verified actors.
            for dx in range(sprite_width):
                value = row[dx ^ 8]
                if value:
                    indexed[top + dy][left + dx] = value

    colors = [vce_word_to_rgb(word(cdram, 0xA464 + (palette * 16 + i) * 2))
              for i in range(16)]
    rgba = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    pixels = rgba.load()
    for y in range(height):
        for x in range(width):
            value = indexed[y][x]
            if value:
                pixels[x, y] = (*colors[value], 255)
    points = [(x, y) for y, row in enumerate(indexed)
              for x, value in enumerate(row) if value]
    if not points:
        raise ValueError(f'frame {frame:02X} has no opaque pixels')
    left = min(x for x, _ in points) // 8 * 8
    top = min(y for _, y in points) // 8 * 8
    right = (max(x for x, _ in points) + 8) // 8 * 8
    bottom = (max(y for _, y in points) + 8) // 8 * 8
    cropped = [row[left:right] for row in indexed[top:bottom]]
    rgba = rgba.crop((left, top, right, bottom))
    return rgba, cropped, pointer, parts, [left - anchor_x, top - anchor_y]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state', type=Path, default=STATE)
    ap.add_argument('--out-dir', type=Path,
                    default=ROOT / 'build/stg1a-review-20261203/event-objects')
    args = ap.parse_args()
    state = parse(decompress(str(args.state)))
    cdram, vram = (state[key][2] for key in ('CDRAM', 'VRAM'))
    if cdram[0xA000:0xA005] != b'STG1A':
        raise ValueError('expected an STG1A state')
    args.out_dir.mkdir(parents=True, exist_ok=True)

    records = []
    atlas_entries = []
    for object_type in OBJECT_TYPES:
        base = RECORD_BASE + object_type * RECORD_SIZE
        template = cdram[base:base + RECORD_SIZE]
        if len(template) != RECORD_SIZE:
            raise ValueError(f'object type {object_type} record is truncated')
        object_class, object_state, animation, palette = template[:4]
        animation_records = []
        for animation_id in (animation, *EXTRA_ANIMATIONS.get(object_type, ())):
            anim_pointer, sequence = animation_sequence(cdram, animation_id)
            animation_records.append({
                'id': animation_id,
                'pointer': anim_pointer,
                'sequence': sequence,
            })
        anim_pointer = animation_records[0]['pointer']
        sequence = animation_records[0]['sequence']
        frames = list(dict.fromkeys(
            frame for record in animation_records
            for frame, _duration in record['sequence']))
        frame_rows = []
        for frame in frames:
            image, indexed, pointer, parts, origin = decode_frame(
                cdram, vram, frame, palette)
            stem = f'type{object_type:02d}_frame{frame:02x}'
            image.save(args.out_dir / f'{stem}.png')
            packed_tiles = pack_sprite(indexed)
            (args.out_dir / f'{stem}.bin').write_bytes(packed_tiles)
            frame_rows.append({'id': frame, 'descriptor': f'{pointer:04X}',
                               'components': parts, 'image': f'{stem}.png',
                               'origin_from_object_anchor': origin,
                               'dimensions': [len(indexed[0]), len(indexed)],
                               'tile_count': len(packed_tiles) // 32,
                               'tiles': f'{stem}.bin'})
            atlas_entries.append((object_type, frame, image.copy()))
        records.append({
            'object_type': object_type,
            'record_offset': f'{base:04X}',
            'record_hex': template.hex(),
            'class_id': object_class,
            'initial_state_byte': object_state,
            'animation_id': animation,
            'animation_pointer': f'{anim_pointer:04X}',
            'palette_id': palette,
            'animation_sequence_frame_duration': [
                {'frame': frame, 'duration_updates': duration}
                for frame, duration in sequence],
            'additional_animation_sequences': [
                {
                    'animation_id': record['id'],
                    'animation_pointer': f'{record["pointer"]:04X}',
                    'frame_duration': [
                        {'frame': frame, 'duration_updates': duration}
                        for frame, duration in record['sequence']],
                }
                for record in animation_records[1:]],
            'extracted_frames': frame_rows,
            'classification': 'unclassified; type and class IDs only',
        })

    columns, cell_w, cell_h, scale = 4, 352, 288, 2
    rows = (len(atlas_entries) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell_w, rows * cell_h), (28, 31, 38))
    draw = ImageDraw.Draw(sheet)
    for i, (object_type, frame, image) in enumerate(atlas_entries):
        x, y = (i % columns) * cell_w, (i // columns) * cell_h
        scaled = image.resize((image.width * scale, image.height * scale),
                              Image.Resampling.NEAREST)
        sheet.paste(scaled, (x + 4, y + 24), scaled)
        draw.text((x + 4, y + 4), f'type {object_type} / frame {frame:02X}',
                  fill=(235, 235, 235))
    sheet.save(args.out_dir / 'atlas.png')
    report = {
        'state': str(args.state),
        'source': 'STG1A event object templates at CDRAM +$A09C + type*19',
        'frame_table': '$A7E4',
        'animation_table': '$A744',
        'sprite_palette_note': 'palette ID is preserved from each template; PNG uses the resident PCE sprite palette block at CDRAM +$A464 (palette 5 also matches the live save CRAM)',
        'objects': records,
        'atlas': 'atlas.png',
        'limitations': [
            'Extracted descriptors and animation table entries do not prove object names or AI behavior.',
            'The animation stepper and gameplay update loop have not yet been validated for these event objects.',
            'Palette and tile data are preserved for later Mega Drive palette allocation.'
        ],
    }
    (args.out_dir / 'report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'extracted {sum(len(o["extracted_frames"]) for o in records)} unique object/frame entries')
    print(f'Wrote {args.out_dir / "atlas.png"} and report.json')


if __name__ == '__main__':
    main()
