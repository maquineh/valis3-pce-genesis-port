#!/usr/bin/env python3
"""Pack the full STG1A room-2 BAT and measured source-camera scroll.

The earlier 40x32 synthetic maps remain intact as a comparison fixture. The
native maps use deduplicated 40-cell rows and a separate fixed window HUD.
"""
import argparse
import json
import struct
from pathlib import Path

from pack_stg1a_event_objects_md import pack_trimmed_layer
from pack_stg1a_room2_script import (
    assign_tile_palette_lines, make_palette_slots, pack_script_tile,
    pack_source_tile, source_tile_colors,
)
from pce_state import decompress, parse


ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / 'game/res/gfx'
STATE = ROOT / 'states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1'
SNAPSHOTS = ROOT / 'build/stg1a-room2-replay-20261204/pce-script-vram-snapshots'
TRACE = ROOT / 'build/stg1a-room2-replay-20261204/pce-script-vram-trace.json'
TILE_BASE, HUD_BASE, HUD_LIMIT = 837, 1364, 1408
HUD_SECOND_BASE, HUD_SECOND_LIMIT = 1432, 1472
NATIVE_DYNAMIC_ACTOR_BASE = 1038
OPAQUE_BLACK = 0x1000
PRELOADED_RANGES = ((226, 354), (490, 506), (630, 758))
ROWS, COLUMNS = 64, 40


def read_hud():
    entries = struct.unpack('>160H', (GFX / 'stage1a_room2_hud.bin').read_bytes())
    old_palette = struct.unpack('>64H', (GFX / 'stage1a_room2_pal.bin').read_bytes()[2:])
    tiles = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    result = []
    for entry in entries:
        if entry & 0x1800:
            raise ValueError('fixed HUD contains an unsupported tile flip')
        line = (entry >> 13) & 3
        tile = tiles[(entry & 0x7ff) * 32:((entry & 0x7ff) + 1) * 32]
        if len(tile) != 32:
            raise ValueError('fixed HUD tile is outside the base atlas')
        result.append((line, [old_palette[line * 16 + index]
                             for byte in tile for index in (byte >> 4, byte & 15)]))
    return result, old_palette


def pack_hud(hud, old_palette, post_slots, assignments):
    tile_data = []
    lookup = {}

    def tile(words, line, slots):
        indexes = [slots[OPAQUE_BLACK if value == 0 else value] for value in words]
        packed = bytes((indexes[i] << 4) | indexes[i + 1] for i in range(0, 64, 2))
        if packed not in lookup:
            index = len(tile_data)
            first_capacity = HUD_LIMIT - HUD_BASE
            lookup[packed] = (HUD_BASE + index if index < first_capacity else
                              HUD_SECOND_BASE + index - first_capacity)
            tile_data.append(packed)
        return lookup[packed] | (line << 13)

    pre_slots = []
    for line in range(3):
        slots = {color: index for index, color in enumerate(old_palette[line * 16:line * 16 + 16])
                 if index and color}
        slots[OPAQUE_BLACK] = next(index for index in range(1, 16)
                                   if old_palette[line * 16 + index] == 0)
        pre_slots.append(slots)

    maps = []
    for phase in ('pre', 'post'):
        slots = pre_slots if phase == 'pre' else post_slots
        black = tile([0] * 64, 0, slots[0])
        values = [black] * (2 * COLUMNS)
        for index, (old_line, pixels) in enumerate(hud):
            line = old_line if phase == 'pre' else assignments[('hud', index)]
            values.append(tile(pixels, line, slots[line]))
        maps.append(struct.pack(f'>{len(values)}H', *values))
    capacity = HUD_LIMIT - HUD_BASE + HUD_SECOND_LIMIT - HUD_SECOND_BASE
    if len(tile_data) > capacity:
        raise ValueError(f'fixed HUD needs {len(tile_data)} tiles; only {capacity} fit')
    return b''.join(tile_data), b''.join(maps), len(tile_data)


def pack_intro(tile_base):
    data = (GFX / 'stage1a_room2_script_sprites.bin').read_bytes()
    entries = json.loads((GFX / 'stage1a_room2_script_sprites.json').read_text())['entries']
    packed = bytearray()
    result = []
    for entry in entries:
        start = entry['tile_offset'] * 32
        original = data[start:start + 16 * 32]
        pixels = [[0] * 32 for _ in range(32)]
        for y in range(32):
            for x in range(32):
                cell = (x // 8) * 4 + y // 8
                byte = original[cell * 32 + (y % 8) * 4 + (x % 8) // 2]
                pixels[y][x] = byte >> 4 if x % 2 == 0 else byte & 15
        chunks, block = pack_trimmed_layer(pixels, len(packed) // 32, 3)
        if len(chunks) != 1:
            raise ValueError('intro frame must fit one trimmed hardware sprite')
        chunk = chunks[0]
        result.append((entry['update'], entry['x'] + chunk['x'], entry['y'] + chunk['y'],
                       chunk['width'], chunk['height'], chunk['tile_base']))
        packed.extend(block)
    if tile_base + len(packed) // 32 > NATIVE_DYNAMIC_ACTOR_BASE:
        raise ValueError('native background and intro sprites overlap the dynamic actor banks')
    return bytes(packed), result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    legacy = ROOT / 'build/stg1a-room2-bg-hud-20261206/legacy-native-pack'
    parser.add_argument('--output-dir', type=Path, default=legacy,
                        help='output directory; legacy packing is isolated by default')
    parser.add_argument('--header', type=Path,
                        default=legacy / 'stage1a_room2_native_assets.h')
    args = parser.parse_args()

    source = parse(decompress(STATE))['CDRAM'][2]
    colors = struct.unpack('<256H', source[0xA264:0xA464])
    old_meta = json.loads((GFX / 'stage1a_room2_script.json').read_text())
    updates = old_meta['first_source_updates']
    switch_index = updates.index(608)
    states = []
    for update in updates:
        vram = (SNAPSHOTS / f'frame_{update:04d}.vram').read_bytes()
        if len(vram) != 65536:
            raise ValueError(f'update {update} has no complete VRAM snapshot')
        words = struct.unpack('<4096H', vram[:8192])
        entries = [words[y * 64 + x] for y in range(ROWS) for x in range(COLUMNS)]
        states.append((update, vram, entries))

    hud, old_palette = read_hud()
    requirements = {}
    for _, vram, entries in states[switch_index:]:
        for entry in entries:
            pattern_id, palette_id = entry & 0x0fff, entry >> 12
            pattern = vram[pattern_id * 32:pattern_id * 32 + 32]
            key = (pattern, palette_id)
            requirements.setdefault(key, source_tile_colors(pattern, palette_id, colors))
    for index, (_, pixels) in enumerate(hud):
        requirements[('hud', index)] = {OPAQUE_BLACK if word == 0 else word for word in pixels}
    assignments, groups, search_nodes = assign_tile_palette_lines(requirements, 3)
    post_palette = [0] * 64
    post_slots = []
    for line, group in enumerate(groups):
        slots = {0: 0}
        for index, color in enumerate(sorted(group - {0}), 1):
            slots[color] = index
            post_palette[line * 16 + index] = 0 if color == OPAQUE_BLACK else color
        post_slots.append(slots)
    if any(OPAQUE_BLACK not in slots for slots in post_slots):
        raise ValueError('each HUD palette line must contain opaque black')

    base = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    lookup = {}
    for index in range(644):
        if any(start <= index < end for start, end in PRELOADED_RANGES):
            continue
        lookup.setdefault(base[index * 32:(index + 1) * 32], index)
    new_tiles, converted, maps = [], {}, []
    pre_slots = make_palette_slots(old_palette)
    quantized = {}
    for state_index, (update, vram, entries) in enumerate(states):
        values = []
        errors = 0
        for entry in entries:
            pattern_id, palette_id = entry & 0x0fff, entry >> 12
            pattern = vram[pattern_id * 32:pattern_id * 32 + 32]
            key = (pattern, palette_id)
            if state_index < switch_index:
                if key not in converted:
                    converted[key] = pack_source_tile(pattern, palette_id, colors, old_palette,
                                                       pre_slots, lookup, new_tiles)
                index, line, mismatch, _distance = converted[key]
                errors += mismatch
            else:
                line = assignments[key]
                packed = pack_script_tile(pattern, palette_id, line, colors, post_slots)
                index = lookup.get(packed)
                if index is None:
                    index = TILE_BASE + len(new_tiles)
                    new_tiles.append(packed)
                    lookup[packed] = index
            values.append(index | (line << 13))
        quantized[str(update)] = errors
        maps.append(values)

    intro_base = TILE_BASE + len(new_tiles)
    intro_data, intro = pack_intro(intro_base)
    hud_data, hud_maps, hud_count = pack_hud(hud, old_palette, post_slots, assignments)

    unique_rows, row_lookup, row_ids = [], {}, []
    for values in maps:
        for y in range(ROWS):
            row = struct.pack(f'>{COLUMNS}H', *values[y * COLUMNS:(y + 1) * COLUMNS])
            if row not in row_lookup:
                row_lookup[row] = len(unique_rows)
                unique_rows.append(row)
            row_ids.append(row_lookup[row])
    row_index = struct.pack(f'>{len(row_ids)}H', *row_ids)
    map_data = row_index + b''.join(unique_rows)
    trace = json.loads(TRACE.read_text(encoding='utf-8'))['traces']
    scroll = [(int(row['camera_y_12_4_raw']) // 16 + 8) & 511 for row in trace]
    if len(scroll) != 1028 or scroll[608] != 312:
        raise ValueError('unexpected source camera trace')

    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        'stage1a_room2_native_maps.bin': map_data,
        'stage1a_room2_native_tiles.bin': b''.join(new_tiles),
        'stage1a_room2_native_pal.bin': bytes((0, 63)) + struct.pack('>64H', *post_palette),
        'stage1a_room2_native_hud_tiles.bin': hud_data,
        'stage1a_room2_native_hud_maps.bin': hud_maps,
        'stage1a_room2_native_intro.bin': intro_data,
        'stage1a_room2_native_scroll.bin': struct.pack(f'>{len(scroll)}H', *scroll),
    }
    for name, contents in outputs.items():
        (args.output_dir / name).write_bytes(contents)

    lines = ['#ifndef VALIS3_STAGE1A_ROOM2_NATIVE_ASSETS_H',
             '#define VALIS3_STAGE1A_ROOM2_NATIVE_ASSETS_H', '',
             '/* Generated by tools/pack_stg1a_room2_native.py. */',
             f'#define STAGE1A_ROOM2_NATIVE_MAP_COUNT {len(states)}',
             f'#define STAGE1A_ROOM2_NATIVE_ROW_INDEX_BYTES {len(row_index)}',
             f'#define STAGE1A_ROOM2_NATIVE_TILE_BASE {TILE_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_TILE_COUNT {len(new_tiles)}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_TILE_BASE {HUD_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_TILE_COUNT {hud_count}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT {min(hud_count, HUD_LIMIT - HUD_BASE)}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_SECOND_BASE {HUD_SECOND_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_TILE_BASE {intro_base}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_TILE_COUNT {len(intro_data) // 32}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_COUNT {len(intro)}',
             'typedef struct { u16 update; u8 x, y, width, height; u16 tile_offset; }',
             '  Stage1ARoom2NativeIntroSprite;',
             'static const Stage1ARoom2NativeIntroSprite stage1a_room2_native_intro[',
             '  STAGE1A_ROOM2_NATIVE_INTRO_COUNT] = {']
    lines.extend('  {%d, %d, %d, %d, %d, %d},' % row for row in intro)
    lines.extend(['};', '#endif', ''])
    args.header.parent.mkdir(parents=True, exist_ok=True)
    args.header.write_text('\n'.join(lines), encoding='utf-8')
    report = {'updates': updates, 'unique_rows': len(unique_rows), 'map_bytes': len(map_data),
              'tile_base': TILE_BASE, 'tile_count': len(new_tiles),
              'intro_base': intro_base, 'intro_tile_count': len(intro_data) // 32,
              'hud_base': HUD_BASE, 'hud_second_base': HUD_SECOND_BASE,
              'hud_tile_count': hud_count,
              'post_palette_line_sizes': [len(group) for group in groups],
              'palette_search_nodes': search_nodes, 'pre_phase_quantized_pixels': quantized}
    (args.output_dir / 'stage1a_room2_native.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
