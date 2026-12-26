#!/usr/bin/env python3
"""Pack room 2 from the matched native Mednafen VRAM/VCE frame trace.

The original synthetic maps and the earlier native packer stay available as
comparison fixtures. The observer records native VRAM, SAT, VCE and main RAM
without changing the emulated game. Source SAT entries authenticate alignment.
"""
import argparse
from hashlib import sha256
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from compare_stg1a_room2_samples import movie_png_frames
from pce2md import pce_color_to_md
from pce_gfx import bg_tile_pixels
from pce_state import decompress, parse
from pack_stg1a_room2_native import (
    GFX, HUD_BASE, HUD_LIMIT, HUD_SECOND_BASE, NATIVE_DYNAMIC_ACTOR_BASE,
    OPAQUE_BLACK, PRELOADED_RANGES, ROOT, STATE, TILE_BASE, pack_hud,
    pack_intro, read_hud,
)
from pack_stg1a_room2_script import (
    assign_tile_palette_lines, make_palette_slots,
)


RECORD_SIZE = 4 + 65536 + 512 + 1024 + 8192
OBSERVATION = ROOT / 'build/stg1a-room2-bg-hud-20261206/native-capture/native-observations.bin'
TRACE = ROOT / 'build/stg1a-room2-replay-20261204/pce-script-vram-trace.json'
HUD_IMAGE = ROOT / 'build/stg1a-room2-pal-audit-20261205/native-gameplay/frame_1461.png'
DYNAMIC = {3: 0x2003, 4: 0x2004, 14: 0x200e}
HUD_DIGIT_COLUMNS = (27, 28, 29)


# These four unused black slots are outside the HUD and early sprite colors.
# VCE 3 and 4 share their resting RGB values with unrelated static pixels.
INTRO_SLOTS = {1: {3: 9, 4: 11}, 2: {3: 8, 4: 9}}


def intro_pattern(pattern, palette, source_colors, pre_slots, lookup):
    pixels = [v for row in bg_tile_pixels(pattern) for v in row]
    candidates = []
    for line, mapping in enumerate(pre_slots):
        try:
            indices = [INTRO_SLOTS[line][v] if palette == 0 and v in (3, 4)
                       else mapping[pce_color_to_md(source_colors[palette * 16 + v])] if v else 0
                       for v in pixels]
        except KeyError:
            continue
        packed = bytes(a << 4 | b for a, b in zip(indices[::2], indices[1::2]))
        candidates.append((packed not in lookup, line, packed))
    if not candidates:
        raise ValueError('no exact intro palette for background pattern')
    return min(candidates)[1:]


def unique_intro():
    # Sprite patterns must remain contiguous, but identical sprites can share a run.
    data, frames = pack_intro(0)
    packed, offsets, result = bytearray(), {}, []
    for update, x, y, w, h, offset in frames:
        block = data[offset * 32:offset * 32 + w * h // 2]
        if block not in offsets:
            offsets[block] = len(packed) // 32
            packed.extend(block)
        result.append((update, x, y, w, h, offsets[block]))
    return bytes(packed), result


def native_frame(update):
    # The native game pauses on update 705 while the dialogue is displayed.
    return 853 + update if update <= 704 else 932 + update


def sampled_hud():
    """Reserve the captured TIME colors in both HUD palettes."""
    hud, old_palette = read_hud()
    image = Image.open(HUD_IMAGE).convert('RGB')
    if image.size != (256, 232):
        raise ValueError('unexpected native HUD capture dimensions')
    for column in HUD_DIGIT_COLUMNS:
        line, _ = hud[2 * 40 + column]
        words = []
        # The native PNG is one scanline above the Mega CD raster.
        for y in range(31, 39):
            for x in range(column * 8, column * 8 + 8):
                rgb = image.getpixel((x, y))
                if any(c % 36 for c in rgb):
                    raise ValueError('HUD capture is not native 3-bit PCE RGB')
                r, g, b = (c // 36 for c in rgb)
                words.append(pce_color_to_md(b | r << 3 | g << 6))
        if any(word not in old_palette[line * 16:line * 16 + 16] for word in words):
            raise ValueError('captured TIME glyph needs a color absent from the intro palette')
        hud[2 * 40 + column] = line, words
    return hud, old_palette


ROOM1_HUD_BASE = 1280


def pack_room1_window():
    """Re-index the shared HUD for the transformation's sprite palette."""
    tiles = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    screen = struct.unpack('>160H', (GFX / 'stage1a_room0_hud.bin').read_bytes())
    palettes = [np.frombuffer((GFX / f'stage1a_room{room}_pal.bin').read_bytes(),
                              dtype='>u2', offset=2).astype(int) for room in (0, 1)]
    rgb = [np.stack([(p >> n) & 7 for n in (1, 5, 9)], axis=1) for p in palettes]
    # Slot zero is transparent over the black backdrop. Type 18 changes
    # three entries on line 3 while this Window stays on screen.
    distance = ((rgb[0][:, None] - rgb[1]) ** 2).sum(axis=2).reshape(64, 4, 16)
    distance[:, 3, 11:14] = 1000
    indices = distance.argmin(axis=2)
    error = distance.min(axis=2)
    patterns, entries = {}, []
    for cell, word in enumerate(screen):
        offset = (word & 2047) * 32
        colors = [(word >> 13 & 3) * 16 + i for b in tiles[offset:offset + 32]
                  for i in (b >> 4, b & 15)]
        line = int(error[colors].sum(axis=0).argmin())
        pixels = indices[colors, line].tolist()
        # The captor and sword pass behind TIME, the portrait and lives.
        # Zero pixels still show sprites even on high-priority HUD tiles.
        if 22 <= cell % 40 <= 25 or not any(pixels):
            line = 1
            pixels = [idx or 5 for idx in indices[colors, line].tolist()]
        packed = bytes(a << 4 | b for a, b in zip(pixels[::2], pixels[1::2]))
        tile = patterns.setdefault(packed, ROOM1_HUD_BASE + len(patterns))
        entries.append(line << 13 | tile)
    return struct.pack('>160H', *entries) + b''.join(patterns), len(patterns)


def pack_clock(hud, old_palette, slots, assignments):
    # The ones digit counts down from 2 to 3 in these ten successive seconds.
    frames = movie_png_frames(HUD_IMAGE.parent / 'capture.mov', set(range(2200, 2800, 60)))
    glyphs = {}
    for frame, image in frames.items():
        digit = (2 - (frame - 2200) // 60) % 10
        glyphs[digit] = [pce_color_to_md((b // 36) | (r // 36) << 3 | (g // 36) << 6)
                         for r, g, b in image.crop((232, 31, 240, 39)).get_flattened_data()]
    if any(glyphs[d] != hud[107 + i][1] for i, d in enumerate((2, 8, 5))):
        raise ValueError('clock glyphs differ from the scripted HUD')
    atlas = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    packed, lines = bytearray(), []
    for room in range(5):
        if room == 4:  # After the scripted palette switch.
            line = assignments[('hud', 107)]
            mapping = dict(slots[line])
            mapping[0] = mapping[OPAQUE_BLACK]
        elif room == 1:
            # Stable greys while Type 16 occupies the regular clock slots.
            line = 1
            mapping = {0: 0, 0x866: 10, 0xaaa: 15, 0xccc: 12}
        elif room == 2:
            line = hud[107][0]
            mapping = {}
            for i in range(1, 16):
                mapping.setdefault(old_palette[line * 16 + i], i)
        else:
            # Match the palette indices of each room's existing "300" HUD.
            entry = struct.unpack_from('>H', (GFX / f'stage1a_room{room}_hud.bin').read_bytes(),
                                       107 * 2)[0]
            line = (entry >> 13) & 3
            offset = (entry & 2047) * 32
            pixels = [v for b in atlas[offset:offset + 32] for v in (b >> 4, b & 15)]
            mapping = dict(zip(glyphs[3], pixels))
            if [mapping[c] for c in glyphs[3]] != pixels:
                raise ValueError(f'room {room} clock palette mismatch')
        lines.append(line)
        for digit in range(10):
            indices = [mapping[c] for c in glyphs[digit]]
            packed.extend(a << 4 | b for a, b in zip(indices[::2], indices[1::2]))
    return bytes(packed), lines


def token(palette, index, source_colors):
    if not index:
        return 0
    if palette == 0 and index in DYNAMIC:
        return DYNAMIC[index]
    return pce_color_to_md(source_colors[palette * 16 + index])


def pack_colors(raw):
    frames = [raw[i:i+6] for i in range(0,len(raw),6)]
    unique = list(dict.fromkeys(frames))
    assert len(unique)<=256 and len(frames)==1028
    return bytes(unique.index(frame) for frame in frames)+b''.join(unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observation', type=Path, default=OBSERVATION)
    parser.add_argument('--trace', type=Path, default=TRACE)
    parser.add_argument('--output-dir', type=Path, default=GFX)
    parser.add_argument('--header', type=Path,
                        default=ROOT / 'game/src/stage1a_room2_native_assets.h')
    args = parser.parse_args()
    rows = json.loads(args.trace.read_text(encoding='utf-8'))['traces']
    raw = np.memmap(args.observation, mode='r', dtype=np.uint8)
    if raw.size != 1501 * RECORD_SIZE:
        raise ValueError('native observer must contain the complete 600â€“2100 capture')
    records = raw.reshape((-1, RECORD_SIZE))
    source_colors = struct.unpack('<256H', parse(decompress(STATE))['CDRAM'][2][0xA264:0xA464])
    hud, old_palette = sampled_hud()
    states, last_bat, color_track = [], None, []
    for update in range(1028):
        frame = native_frame(update)
        record = records[frame - 600]
        if int.from_bytes(record[:4].tobytes(), 'little') != frame:
            raise ValueError(f'observer frame {frame} is out of sequence')
        vram = record[4:4 + 65536]
        sat_bytes = record[4 + 65536:4 + 65536 + 512]
        sat_words = struct.unpack('<256H', sat_bytes.tobytes())
        observed = {sat_words[i:i + 4] for i in range(0, 256, 4)}
        wanted = {(s['y_raw'], s['x_raw'], s['pattern'], s['attributes'])
                  for s in rows[update]['source_sat']}
        if update < 1027 and not wanted.issubset(observed):
            raise ValueError(f'native SAT does not match source update {update}')
        color_bytes = record[4 + 65536 + 512:4 + 65536 + 512 + 1024]
        colors = struct.unpack('<512H', color_bytes.tobytes())
        color_track.extend(pce_color_to_md(colors[index]) for index in DYNAMIC)
        bat = vram[:8192].copy().view('<u2').reshape(64, 64)[:, :32]
        signature = bat.tobytes()
        if signature != last_bat or update == 9:
            states.append({'update': 1 if update == 0 else update + 1,
                           'source_update': update, 'visible': {}})
            last_bat = signature
        state = states[-1]
        scroll = (int(rows[update]['camera_y_12_4_raw']) // 16 + 8) & 511
        visible_rows = set(((np.arange(49, 224) + scroll) % 512 // 8).tolist())
        for y in visible_rows:
            for x in range(32):
                entry = int(bat[y, x])
                tile, palette = entry & 4095, entry >> 12
                key = bytes(vram[tile * 32:(tile + 1) * 32]), palette
                previous = state['visible'].setdefault((y, x), key)
                if previous != key:
                    raise ValueError(f'visible source pattern changed at update {update}, {x},{y}')
    if states[1]['update'] != 10 or 608 not in [s['update'] for s in states]:
        raise ValueError('unexpected native map or palette transition')

    requirements = {}
    for state in states[1:]:
        for key in state['visible'].values():
            if key not in requirements:
                pattern, palette = key
                requirements[key] = {token(palette, index, source_colors)
                                     for row in bg_tile_pixels(pattern) for index in row} | {0}
    for index, (_, pixels) in enumerate(hud):
        requirements[('hud', index)] = {
            OPAQUE_BLACK if word == 0 else word for word in pixels} | {0}
    # This actor color needs an exact slot alongside the background/HUD colors.
    requirements[('actor', 0)] = {0, 0x440}
    # Keep Type 22's most common colors on the same two background lines.
    requirements[('actor', 1)] = {0, OPAQUE_BLACK, 0x666, 0xCCC, 0x202}
    requirements[('actor', 2)] = {0, 0x444, 0x888}
    assignments, groups, search_nodes = assign_tile_palette_lines(requirements, 3)
    post_palette = [0] * 64
    slots = []
    dynamic_destinations = {}
    for line, group in enumerate(groups):
        mapping = {0: 0}
        for index, color in enumerate(sorted(group - {0}), 1):
            mapping[color] = index
            if color == OPAQUE_BLACK:
                word = 0
            elif color in DYNAMIC.values():
                source_index = next(k for k, v in DYNAMIC.items() if v == color)
                dynamic_destinations.setdefault(source_index, []).append(line * 16 + index)
                word = 0
            else:
                word = color
            post_palette[line * 16 + index] = word
        slots.append(mapping)
    if any(len(dynamic_destinations.get(index, [])) != 1 for index in DYNAMIC):
        raise ValueError('animated VCE colors must each occupy exactly one CRAM slot')

    base = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    lookup = {}
    for index in range(644):
        if not any(start <= index < end for start, end in PRELOADED_RANGES):
            lookup.setdefault(base[index * 32:(index + 1) * 32], index)
    new_tiles, converted, maps = [], {}, []
    pre_slots = make_palette_slots(old_palette)
    for state_index, state in enumerate(states):
        values = [836] * (64 * 40)  # Base atlas's transparent blank cell.
        for (y, x), key in state['visible'].items():
            pattern, palette = key
            if state_index == 0:
                if key not in converted:
                    converted[key] = intro_pattern(pattern, palette, source_colors,
                                                    pre_slots, lookup)
                line, packed = converted[key]
            else:
                line = assignments[key]
                packed = bytearray()
                for row in bg_tile_pixels(pattern):
                    indices = [slots[line][token(palette, value, source_colors)] for value in row]
                    packed.extend(indices[i] << 4 | indices[i + 1] for i in range(0, 8, 2))
                packed = bytes(packed)
            tile = lookup.get(packed)
            if tile is None:
                tile = TILE_BASE + len(new_tiles)
                lookup[packed] = tile
                new_tiles.append(packed)
            values[y * 40 + x] = tile | line << 13
        maps.append(values)
    intro_base = TILE_BASE + len(new_tiles)
    intro, intro_frames = unique_intro()
    if intro_base + len(intro) // 32 > NATIVE_DYNAMIC_ACTOR_BASE:
        raise ValueError('background and intro sprites overlap dynamic actor tiles')
    hud_tiles, hud_maps, hud_count = pack_hud(hud, old_palette, slots, assignments)
    room1_window, room1_count = pack_room1_window()
    clock_tiles, clock_lines = pack_clock(hud, old_palette, slots, assignments)
    unique_rows, row_lookup, row_ids = [], {}, []
    for values in maps:
        for y in range(64):
            row = struct.pack('>40H', *values[y * 40:(y + 1) * 40])
            if row not in row_lookup:
                row_lookup[row] = len(unique_rows)
                unique_rows.append(row)
            row_ids.append(row_lookup[row])
    row_index = struct.pack(f'>{len(row_ids)}H', *row_ids)
    scroll = [(int(row['camera_y_12_4_raw']) // 16 + 8) & 511 for row in rows]
    updates = [state['update'] for state in states]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        'stage1a_clock_tiles.bin': clock_tiles,
        'stage1a_room1_window.bin': room1_window,
        'stage1a_room2_native_maps.bin': row_index + b''.join(unique_rows),
        'stage1a_room2_native_tiles.bin': b''.join(new_tiles),
        'stage1a_room2_native_pal.bin': bytes((0, 63)) + struct.pack('>64H', *post_palette),
        'stage1a_room2_native_hud_tiles.bin': hud_tiles,
        'stage1a_room2_native_hud_maps.bin': hud_maps,
        'stage1a_room2_native_intro.bin': intro,
        'stage1a_room2_native_scroll.bin': struct.pack(f'>{len(scroll)}H', *scroll),
        'stage1a_room2_native_colors.bin': pack_colors(struct.pack(f'>{len(color_track)}H', *color_track)),
    }
    for name, contents in outputs.items():
        (args.output_dir / name).write_bytes(contents)
    destination = [dynamic_destinations[index][0] for index in DYNAMIC]
    actor_slots = [line * 16 + slots[line][0x440]
                   for line in range(3) if 0x440 in slots[line]]
    intro_slots = [line * 16 + slot for line, mapping in INTRO_SLOTS.items()
                   for slot in mapping.values()]
    if any(old_palette[i] for i in intro_slots):
        raise ValueError('reserved intro slot is occupied')
    lines = ['#ifndef VALIS3_STAGE1A_ROOM2_NATIVE_ASSETS_H',
             '#define VALIS3_STAGE1A_ROOM2_NATIVE_ASSETS_H', '',
             '/* Generated by tools/pack_stg1a_room2_native_timed.py. */',
             f'#define STAGE1A_ROOM1_HUD_BASE {ROOM1_HUD_BASE}',
             f'#define STAGE1A_ROOM1_HUD_COUNT {room1_count}',
             f'#define STAGE1A_ROOM2_NATIVE_MAP_COUNT {len(states)}',
             f'#define STAGE1A_ROOM2_NATIVE_ROW_INDEX_BYTES {len(row_index)}',
             f'#define STAGE1A_ROOM2_NATIVE_PALETTE_SWITCH_MAP {updates.index(10)}',
             f'#define STAGE1A_ROOM2_NATIVE_PALETTE_REFRESH_MAP {updates.index(608)}',
             f'#define STAGE1A_ROOM2_NATIVE_COLOR_COUNT {len(destination)}',
             f'#define STAGE1A_ROOM2_NATIVE_TILE_BASE {TILE_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_TILE_COUNT {len(new_tiles)}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_TILE_BASE {HUD_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_TILE_COUNT {hud_count}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_FIRST_COUNT {min(hud_count, HUD_LIMIT - HUD_BASE)}',
             f'#define STAGE1A_ROOM2_NATIVE_HUD_SECOND_BASE {HUD_SECOND_BASE}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_TILE_BASE {intro_base}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_TILE_COUNT {len(intro) // 32}',
             f'#define STAGE1A_ROOM2_NATIVE_INTRO_COUNT {len(intro_frames)}',
             'static const u16 stage1a_room2_native_updates[STAGE1A_ROOM2_NATIVE_MAP_COUNT] = {',
             '  ' + ', '.join(map(str, updates)), '};',
             'static const u8 stage1a_room2_native_color_slots[STAGE1A_ROOM2_NATIVE_COLOR_COUNT] = {',
             '  ' + ', '.join(map(str, destination)), '};',
             'static const u8 stage1a_clock_lines[] = {' + ', '.join(map(str, [*clock_lines[:4], 0])) + '};',
             'static const u8 stage1a_room2_intro_color_slots[] = {',
             '  ' + ', '.join(map(str, intro_slots)), '};',
             'typedef struct { u16 update; u8 x, y, width, height; u16 tile_offset; }',
             '  Stage1ARoom2NativeIntroSprite;',
             'static const Stage1ARoom2NativeIntroSprite stage1a_room2_native_intro[',
             '  STAGE1A_ROOM2_NATIVE_INTRO_COUNT] = {']
    lines.extend('  {%d, %d, %d, %d, %d, %d},' % row for row in intro_frames)
    lines.extend(['};', '#endif', ''])
    args.header.parent.mkdir(parents=True, exist_ok=True)
    args.header.write_text('\n'.join(lines), encoding='utf-8')
    report = {'updates': updates, 'unique_rows': len(unique_rows),
              'map_bytes': len(outputs['stage1a_room2_native_maps.bin']),
              'tile_base': TILE_BASE, 'tile_count': len(new_tiles),
              'intro_base': intro_base, 'intro_tile_count': len(intro) // 32,
              'hud_base': HUD_BASE, 'hud_second_base': HUD_SECOND_BASE,
              'hud_tile_count': hud_count, 'palette_search_nodes': search_nodes,
              'palette_switch_update': 10, 'palette_refresh_update': 608,
              'intro_cram_indices': intro_slots, 'dynamic_source_indices': list(DYNAMIC), 'dynamic_cram_indices': destination,
              'reserved_actor_cram_indices': actor_slots,
              'pre_intro_quantized_pixels': 0,
              'source_viewport_columns': 32, 'hud_time_source': str(HUD_IMAGE),
              'hud_time_scope': 'campaign clock paused during room 2',
              'observation_sha256': sha256(raw).hexdigest(),
              'trace_sha256': sha256(args.trace.read_bytes()).hexdigest(),
              'hud_source_sha256': sha256(HUD_IMAGE.read_bytes()).hexdigest()}
    (args.output_dir / 'stage1a_room2_native.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
