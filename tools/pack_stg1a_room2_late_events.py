#!/usr/bin/env python3
"""Pack the room-2 event actors for the post-update-608 script palette."""
import argparse
from collections import Counter, defaultdict
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from extract_stg1a_event_objects import (
    ANIM_TABLE, EXTRA_ANIMATIONS, RECORD_BASE, RECORD_SIZE,
    animation_sequence, decode_frame,
)
from pce2md import pce_color_to_md
from pack_stage_state import load
from pack_stg1a_event_objects_md import GFX, pack_trimmed_layer
from pack_state_window import used_colors_by_line
from render_pce_state import word

OBJECTS = (22, 19, 20)
TYPE22_FRAME = 125
ROOM2_EVENT_TILE_BASE = 1112
PRELOADED_FRAME_BANKS = {(19, 50): 226, (19, 51): 630, (20, 52): 490}
EARLY_TYPE20_FRAME_BANK = (1920, 8)
VDP_BUFFER_BASES = {22: ROOM2_EVENT_TILE_BASE, 19: 1664, 20: 1920}
NATIVE_VDP_BUFFER_BASES = {22: ROOM2_EVENT_TILE_BASE, 19: 1038, 20: 1097}
# The same buffers hold the untrimmed pre-switch frames as well.
EARLY_VDP_BUFFER_CAPACITIES = {22: 252, 19: 128, 20: 16}
NATIVE_EARLY_VDP_BUFFER_CAPACITIES = {22: 150, 19: 32, 20: 8}
RESERVED_VRAM_BYTE_RANGES = (
    ('SAT', 0xB800, 0xBA80),
    ('HScroll', 0xBC00, 0xBC04),
    ('PlaneA', 0xC000, 0xD000),
    ('PlaneB', 0xE000, 0xF000),
)


def md_rgb(color):
    return ((color >> 1) & 7, (color >> 5) & 7, (color >> 9) & 7)


def late_background_slots():
    meta = json.loads((GFX / 'stage1a_room2_script.json').read_text())
    maps = (GFX / 'stage1a_room2_script_maps.bin').read_bytes()
    map_count = int(meta['map_count'])
    map_size = int(meta['map_bytes']) // map_count
    switch_index = int(meta['palette_switch_map_index'])
    tiles = bytearray(2048 * 32)
    resources = (
        (0, GFX / 'stage1a_state_tiles.bin'),
        (644, GFX / 'stage1a_state_actors.bin'),
        (int(meta['new_tile_base']), GFX / 'stage1a_room2_script_tiles.bin'),
    )
    for tile_base, path in resources:
        data = path.read_bytes()
        tiles[tile_base * 32:tile_base * 32 + len(data)] = data

    screens = []
    hud = (GFX / 'stage1a_room2_hud.bin').read_bytes()
    screens.append([(entry & 0x07FF, (entry >> 13) & 3)
                    for (entry,) in struct.iter_unpack('>H', hud)])
    for index in range(switch_index, map_count):
        start = index * map_size
        data = maps[start:start + map_size]
        screens.append([(entry & 0x07FF, (entry >> 13) & 3)
                        for (entry,) in struct.iter_unpack('>H', data)])
    return used_colors_by_line(screens, tiles)


def native_background_layout():
    meta = json.loads((GFX / 'stage1a_room2_native.json').read_text())
    data = (GFX / 'stage1a_room2_native_maps.bin').read_bytes()
    updates = meta['updates']
    index_size = len(updates) * 64 * 2
    indexes = struct.unpack_from(f'>{len(updates) * 64}H', data)
    maps = []
    for map_index in range(len(updates)):
        entries = []
        for row in range(64):
            offset = index_size + indexes[map_index * 64 + row] * 80
            entries.extend(struct.unpack_from('>40H', data, offset))
        maps.append(entries)
    hud_data = (GFX / 'stage1a_room2_native_hud_maps.bin').read_bytes()
    post_hud = struct.unpack_from('>240H', hud_data, 240 * 2)

    tiles = bytearray(2048 * 32)
    base = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    tiles[:len(base)] = base
    native = (GFX / 'stage1a_room2_native_tiles.bin').read_bytes()
    tiles[meta['tile_base'] * 32:meta['tile_base'] * 32 + len(native)] = native
    hud = (GFX / 'stage1a_room2_native_hud_tiles.bin').read_bytes()
    first_count = min(meta['hud_tile_count'], 44)
    first = first_count * 32
    tiles[meta['hud_base'] * 32:meta['hud_base'] * 32 + first] = hud[:first]
    tiles[meta['hud_second_base'] * 32:meta['hud_second_base'] * 32 + len(hud) - first] = hud[first:]
    switch = updates.index(meta.get('palette_switch_update', 608))
    screens = [[(entry & 0x7ff, (entry >> 13) & 3) for entry in values]
               for values in maps[switch:] + [post_hud]]
    used_tiles = {entry & 0x7ff for values in maps for entry in values}
    protected = {divmod(index, 16) for index in meta.get('dynamic_cram_indices', [])}
    actor_slots = {divmod(index, 16) for index in meta.get('reserved_actor_cram_indices', [])}
    return used_colors_by_line(screens, tiles), used_tiles, protected, actor_slots


def source_frames(cdram, vram):
    result = {}
    for object_type in OBJECTS:
        base = RECORD_BASE + object_type * RECORD_SIZE
        animation = cdram[base + 2]
        palette_id = cdram[base + 3]
        animations = (animation, *EXTRA_ANIMATIONS.get(object_type, ()))
        frame_ids = []
        for animation_id in animations:
            _pointer, sequence = animation_sequence(cdram, animation_id)
            frame_ids.extend(frame for frame, _duration in sequence)
        frames = {}
        for frame_id in dict.fromkeys(frame_ids):
            image, indexed, _descriptor, parts, origin = decode_frame(
                cdram, vram, frame_id, palette_id)
            frames[frame_id] = {
                'image': image,
                'indexed': indexed,
                'parts': parts,
                'origin': origin,
                'palette_id': palette_id,
            }
        result[object_type] = frames
    return result


def source_frame_counts(trace_path, frames):
    traces = json.loads(trace_path.read_text(encoding='utf-8'))['traces']
    counts = Counter()
    patterns = {
        (object_type, frame_id): {part['pattern'] for part in data['parts']}
        for object_type, object_frames in frames.items()
        for frame_id, data in object_frames.items()
    }
    for row in traces:
        if row['source_update'] < 608:
            continue
        sat_patterns = {entry['pattern'] for entry in row['source_sat']}
        if sat_patterns & patterns[(22, TYPE22_FRAME)]:
            counts[(22, TYPE22_FRAME)] += 1
        for obj in row['runtime_state']['event_objects_22_23']:
            if obj['type'] not in (19, 20):
                continue
            key = (obj['type'], obj['frame'])
            if sat_patterns & patterns[key]:
                counts[key] += 1
    return counts


def source_palette_colors(cdram, palette_id):
    return [pce_color_to_md(word(cdram,
        0xA464 + (palette_id * 16 + index) * 2)) for index in range(16)]


def allocate_palette(cdram, frames, frame_counts, palette, background_used,
                     protected=None, actor_slots=None):
    protected = protected or set()
    actor_slots = actor_slots or set()
    weights = {object_type: Counter() for object_type in OBJECTS}
    weights_by_palette = {0: Counter(), 5: Counter()}
    colors_for_palette = {}
    for object_type, object_frames in frames.items():
        palette_id = next(iter(object_frames.values()))['palette_id']
        colors = source_palette_colors(cdram, palette_id)
        colors_for_palette[palette_id] = colors
        for frame_id, frame in object_frames.items():
            count = max(1, frame_counts[(object_type, frame_id)])
            for row in frame['indexed']:
                for index, occurrences in Counter(value for value in row if value).items():
                    weights[object_type][colors[index]] += occurrences * count
                    weights_by_palette[palette_id][colors[index]] += occurrences * count

    allocated = {}
    updated_palette = palette[:]
    free_by_palette = {
        line: [slot for slot in range(1, 16)
               if slot not in background_used[line] and
               (line, slot) not in protected and (line, slot) not in actor_slots]
        for line in range(4)
    }
    initial_free = {line: slots[:] for line, slots in free_by_palette.items()}

    def exact_slots(color):
        return [(line, slot) for line in range(4) for slot in range(1, 16)
                if (line, slot) not in protected and updated_palette[line * 16 + slot] == color]

    def claim(color, preferred_lines, free_lines):
        if color in allocated:
            return allocated[color]
        matches = exact_slots(color)
        if matches:
            allocated[color] = min(matches, key=lambda item: (
                preferred_lines.index(item[0]) if item[0] in preferred_lines else 9,
                item[0], item[1]))
            line, slot = allocated[color]
            if slot in free_by_palette[line]:
                free_by_palette[line].remove(slot)
            return allocated[color]
        candidate = next(((line, slot) for line in free_lines
                          for slot in free_by_palette[line]), None)
        if candidate is None:
            candidate = next(((line, slot) for line in range(4)
                              for slot in free_by_palette[line]), None)
        if candidate is not None:
            line, slot = candidate
            free_by_palette[line].remove(slot)
            updated_palette[line * 16 + slot] = color
            allocated[color] = candidate
            return candidate

        source_rgb = md_rgb(color)
        allocated[color] = min(
            ((sum((a - b) ** 2 for a, b in zip(source_rgb,
                md_rgb(updated_palette[line * 16 + slot]))), line, slot)
             for line in range(4) for slot in range(1, 16) if (line, slot) not in protected),
            key=lambda item: item)
        _error, line, slot = allocated[color]
        allocated[color] = (line, slot)
        return allocated[color]

    # Keep the persistent Type 22 blocks first; then allocate the shared
    # Type 19/20 palette by observed pixel exposure across both actors.
    for palette_id in (0, 5):
        preferred = ([1, 3, 0, 2] if palette_id == 0 else [3, 1, 0, 2])
        free_lines = ([3, 1, 0, 2] if protected and palette_id == 0 else preferred)
        for color, _weight in weights_by_palette[palette_id].most_common():
            claim(color, preferred, free_lines)

    mappings = {}
    for object_type, object_frames in frames.items():
        palette_id = next(iter(object_frames.values()))['palette_id']
        source_colors = colors_for_palette[palette_id]
        mappings[object_type] = [
            ((0, 0) if index == 0 or source_colors[index] not in allocated
             else allocated[source_colors[index]])
            for index in range(16)
        ]

    return updated_palette, mappings, {
        'background_used_slots': [sorted(slots) for slots in background_used],
        'free_slots_before_allocation': {
            str(line): slots for line, slots in initial_free.items()},
        'free_slots_after_allocation': {
            str(line): slots for line, slots in free_by_palette.items()},
        'event_color_assignments': {
            f'{color:03X}': {'line': line, 'slot': slot,
                             'result_color': f'{updated_palette[line * 16 + slot]:03X}'}
            for color, (line, slot) in allocated.items()},
    }


def md_color_rgb(color):
    return tuple(component * 255 // 7 for component in md_rgb(color))


def room2_map_tile_ids():
    meta = json.loads((GFX / 'stage1a_room2_script.json').read_text())
    maps = (GFX / 'stage1a_room2_script_maps.bin').read_bytes()
    map_count = int(meta['map_count'])
    map_size = int(meta['map_bytes']) // map_count
    used = set()
    for index in range(map_count):
        data = maps[index * map_size:(index + 1) * map_size]
        used.update(entry & 0x07FF for (entry,) in
                    struct.iter_unpack('>H', data))
    hud = (GFX / 'stage1a_room2_hud.bin').read_bytes()
    used.update(entry & 0x07FF for (entry,) in struct.iter_unpack('>H', hud))
    return used


def pack_frames(frames, mappings, palette, used_tiles=None, native=False):
    blob = bytearray()
    frame_rows = []
    chunk_rows = []
    asset_rows = []
    frame_quality = []
    capacities = dict(NATIVE_EARLY_VDP_BUFFER_CAPACITIES if native else
                      EARLY_VDP_BUFFER_CAPACITIES)
    for object_type in OBJECTS:
        for frame_id, frame in frames[object_type].items():
            indexed = frame['indexed']
            width, height = len(indexed[0]), len(indexed)
            mapping = mappings[object_type]
            layer_lines = sorted({mapping[value][0]
                                  for row in indexed for value in row if value})
            rom_offset = len(blob) // 32
            vdp_offset = 0
            first_chunk = len(chunk_rows)
            exact = opaque = error = 0
            source_pixels = frame['image'].load()
            for layer_line in layer_lines:
                remapped = [[mapping[value][1] if value and
                             mapping[value][0] == layer_line else 0
                             for value in row] for row in indexed]
                chunks, packed = pack_trimmed_layer(remapped, vdp_offset,
                                                    layer_line)
                for chunk in chunks:
                    chunk_rows.append((
                        chunk['tile_base'], chunk['x'], chunk['y'],
                        chunk['width'], chunk['height'], layer_line))
                for y, row in enumerate(indexed):
                    for x, source_index in enumerate(row):
                        if not source_index or mapping[source_index][0] != layer_line:
                            continue
                        target = palette[layer_line * 16 + mapping[source_index][1]]
                        exact += source_pixels[x, y][:3] == md_color_rgb(target)
                        error += sum(abs(a - b) for a, b in
                                     zip(source_pixels[x, y][:3], md_color_rgb(target)))
                        opaque += 1
                blob.extend(packed)
                vdp_offset += len(packed) // 32
            chunk_count = len(chunk_rows) - first_chunk
            frame_rows.append((object_type, frame_id, 0, width, height,
                               first_chunk, chunk_count,
                               frame['origin'][0], frame['origin'][1]))
            asset_rows.append((object_type, frame_id, rom_offset,
                               vdp_offset, -1))
            if not native or (object_type, frame_id) not in PRELOADED_FRAME_BANKS:
                capacities[object_type] = max(capacities[object_type], vdp_offset)
            frame_quality.append({
                'object_type': object_type,
                'frame': frame_id,
                'tile_count': vdp_offset,
                'exact_rgb_pixels': exact,
                'opaque_pixels': opaque,
                'exact_rgb_percent': round(100 * exact / opaque, 2),
                'mean_absolute_rgb_error_8bit': round(error / (opaque * 3), 3),
            })

    vdp_bases = dict(NATIVE_VDP_BUFFER_BASES if native else VDP_BUFFER_BASES)
    reserved_ranges = RESERVED_VRAM_BYTE_RANGES
    if native:
        meta = json.loads((GFX / 'stage1a_room2_native.json').read_text())
        reserved_ranges = (
            ('native background and intro', meta['tile_base'] * 32,
             (meta['intro_base'] + meta['intro_tile_count']) * 32),
            ('HUD tiles 1', meta['hud_base'] * 32, 0xB000),
            ('window map', 0xB000, 0xB300),
            ('HUD tiles 2', meta['hud_second_base'] * 32,
             (meta['hud_second_base'] + max(0, meta['hud_tile_count'] - 44)) * 32),
            ('SAT', 0xB800, 0xBA80), ('HScroll', 0xBC00, 0xBC04),
            ('64-row planes', 0xC000, 0x10000),
        )
    vdp_end = max(vdp_bases[object_type] + capacities[object_type]
                  for object_type in OBJECTS)
    buffers = []
    for object_type in OBJECTS:
        start = vdp_bases[object_type] * 32
        end = (vdp_bases[object_type] + capacities[object_type]) * 32
        if vdp_bases[object_type] < 0 or end > 0x10000:
            raise ValueError(f'Type {object_type} VDP buffer exceeds VRAM')
        for name, table_start, table_end in reserved_ranges:
            if start < table_end and table_start < end:
                raise ValueError(
                    f'Type {object_type} VDP buffer overlaps {name}: '
                    f'${max(start, table_start):04X}-'
                    f'${min(end, table_end) - 1:04X}')
        buffers.append((start, end, object_type))
    buffers.sort()
    for left, right in zip(buffers, buffers[1:]):
        if left[1] > right[0]:
            raise ValueError(
                f'Type {left[2]} and {right[2]} VDP buffers overlap')
    # Map-free pattern intervals keep the fast Type19 animation resident
    # before the palette switch, avoiding repeated large DMA uploads.
    if used_tiles is None:
        used_tiles = room2_map_tile_ids()
    if native:
        for object_type in OBJECTS:
            base = vdp_bases[object_type]
            end = base + capacities[object_type]
            if any(tile in used_tiles for tile in range(base, end)):
                raise ValueError(f'Type {object_type} buffer overlaps a native map tile')
    early_base, early_count = (vdp_bases[20], capacities[20]) if native else EARLY_TYPE20_FRAME_BANK
    if any(tile in used_tiles for tile in range(early_base,
                                                 early_base + early_count)):
        raise ValueError('early Type20 bank overlaps a room-2 map tile')
    mapped_asset_rows = []
    preloaded_banks = {}
    for row in asset_rows:
        object_type, frame_id, rom_offset, tile_count, _unused = row
        if (object_type, frame_id) in PRELOADED_FRAME_BANKS:
            base = PRELOADED_FRAME_BANKS[(object_type, frame_id)]
            preloaded_banks[f'{object_type}:{frame_id}'] = base
        else:
            base = vdp_bases[object_type]
        if (object_type, frame_id) in PRELOADED_FRAME_BANKS:
            end = base + tile_count
            if any(tile in used_tiles for tile in range(base, end)):
                raise ValueError(f'preloaded bank {base}..{end - 1} overlaps a room-2 map tile')
        mapped_asset_rows.append((object_type, frame_id, rom_offset,
                                  tile_count, base))
    asset_rows = mapped_asset_rows
    frame_rows = [(*row[:2], row[2], row[3], row[4], row[5], row[6],
                   row[7], row[8]) for row in frame_rows]
    return (blob, frame_rows, chunk_rows, asset_rows, capacities,
            vdp_bases, frame_quality, preloaded_banks)


def emit_header(path, tile_count, frame_rows, chunk_rows, asset_rows,
                capacities, vdp_bases):
    lines = [
        '#ifndef VALIS3_STAGE1A_ROOM2_LATE_EVENT_ASSETS_H',
        '#define VALIS3_STAGE1A_ROOM2_LATE_EVENT_ASSETS_H',
        '',
        '/* Generated by tools/pack_stg1a_room2_late_events.py. */',
        f'#define STAGE1A_ROOM2_LATE_EVENT_TILE_COUNT {tile_count}',
        f'#define STAGE1A_ROOM2_LATE_FRAME_COUNT {len(frame_rows)}',
        f'#define STAGE1A_ROOM2_LATE_CHUNK_COUNT {len(chunk_rows)}',
        f'#define STAGE1A_ROOM2_LATE_ASSET_COUNT {len(asset_rows)}',
    ]
    for object_type in OBJECTS:
        label = {22: 'TYPE22', 19: 'TYPE19', 20: 'TYPE20'}[object_type]
        lines.append(f'#define STAGE1A_ROOM2_LATE_{label}_VDP_BASE {vdp_bases[object_type]}')
        lines.append(f'#define STAGE1A_ROOM2_LATE_{label}_VDP_CAPACITY {capacities[object_type]}')
    lines.extend([
        '',
        'typedef struct {',
        '  u16 tile_offset;',
        '  s16 x, y;',
        '  u8 width, height, palette;',
        '} Stage1ARoom2LateChunk;',
        '',
        'typedef struct {',
        '  u8 object_type, frame, horizontal_flip, width, height;',
        '  u16 first_chunk, chunk_count;',
        '  s16 origin_x, origin_y;',
        '} Stage1ARoom2LateFrame;',
        '',
        'typedef struct {',
        '  u8 object_type, frame;',
        '  u16 rom_tile_offset, tile_count, vdp_tile_base;',
        '} Stage1ARoom2LateAsset;',
        '',
        'static const Stage1ARoom2LateChunk stage1a_room2_late_chunks[',
        '  STAGE1A_ROOM2_LATE_CHUNK_COUNT] = {',
    ])
    lines.extend('  {%d, %d, %d, %d, %d, %d},' % row for row in chunk_rows)
    lines.extend([
        '};',
        '',
        'static const Stage1ARoom2LateFrame stage1a_room2_late_frames[',
        '  STAGE1A_ROOM2_LATE_FRAME_COUNT] = {',
    ])
    lines.extend('  {%d, %d, %d, %d, %d, %d, %d, %d, %d},' % row
                 for row in frame_rows)
    lines.extend([
        '};',
        '',
        'static const Stage1ARoom2LateAsset stage1a_room2_late_assets[',
        '  STAGE1A_ROOM2_LATE_ASSET_COUNT] = {',
    ])
    lines.extend('  {%d, %d, %d, %d, %d},' % row for row in asset_rows)
    lines.extend(['};', '', '#endif', ''])
    path.write_text('\n'.join(lines), encoding='utf-8')


def main():
    global GFX
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=ROOT / 'states' /
        'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
    parser.add_argument('--trace', type=Path, required=True,
                        help='full PCE source update trace for room 2')
    parser.add_argument('--output-dir', type=Path,
                        default=ROOT / 'build/stg1a-room2-late-events')
    parser.add_argument('--native', action='store_true',
                        help='allocate colors against the native scrolling map and fixed HUD')
    parser.add_argument('--gfx-dir', type=Path, default=GFX,
                        help='graphics directory used for inputs and generated resources')
    parser.add_argument('--header', type=Path,
                        default=ROOT / 'game/src/stage1a_room2_late_event_assets.h')
    args = parser.parse_args()
    GFX = args.gfx_dir

    state = load(args.state)
    cdram, vram = state['CDRAM'], state['VRAM']
    frames = source_frames(cdram, vram)
    frame_counts = source_frame_counts(args.trace, frames)
    for object_type in OBJECTS:
        frames[object_type] = {
            frame_id: frame for frame_id, frame in frames[object_type].items()
            if frame_counts[(object_type, frame_id)]
        }
    required_frames = {(22, TYPE22_FRAME), *PRELOADED_FRAME_BANKS}
    if not required_frames.issubset({
        (object_type, frame_id)
        for object_type, object_frames in frames.items()
        for frame_id in object_frames
    }):
        raise ValueError('PCE replay omitted a required preloaded actor frame')
    palette_name = ('stage1a_room2_native_pal.bin' if args.native else
                    'stage1a_room2_script_pal.bin')
    palette_resource = (GFX / palette_name).read_bytes()
    if len(palette_resource) != 130:
        raise ValueError('room-2 script palette must contain 64 CRAM entries')
    palette = list(struct.unpack_from('>64H', palette_resource, 2))
    if args.native:
        background_used, used_tiles, protected, actor_slots = native_background_layout()
    else:
        background_used, used_tiles = late_background_slots(), None
        protected = set()
        actor_slots = set()
    late_palette, mappings, allocation_report = allocate_palette(
        cdram, frames, frame_counts, palette, background_used, protected, actor_slots)
    (blob, frame_rows, chunk_rows, asset_rows, capacities,
     vdp_bases, quality, preloaded_banks) = pack_frames(
        frames, mappings, late_palette, used_tiles, native=args.native)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    palette_path = GFX / ('stage1a_room2_native_pal_late.bin' if args.native else
                          'stage1a_room2_script_pal_late.bin')
    palette_path.write_bytes(palette_resource[:2] +
                             struct.pack('>64H', *late_palette))
    tiles_path = GFX / 'stage1a_room2_late_event_tiles.bin'
    # Avoid rewriting a byte-identical atlas when only bank descriptors change.
    if not tiles_path.is_file() or tiles_path.read_bytes() != blob:
        tiles_path.write_bytes(blob)
    header_path = args.header
    tile_count = len(blob) // 32
    emit_header(header_path, tile_count, frame_rows, chunk_rows, asset_rows,
                capacities, vdp_bases)
    report = {
        'source_state': str(args.state),
        'source_trace': str(args.trace),
        'script_palette_source': palette_name,
        'palette_colors': 64,
        'late_background_and_hud_slots_preserved': True,
        'palette_allocation': allocation_report,
        'palette_line_words': [late_palette[line * 16:(line + 1) * 16]
                               for line in range(4)],
        'vdp_tile_base': ROOM2_EVENT_TILE_BASE,
        'vdp_actor_bank_bases': vdp_bases,
        'vdp_actor_bank_capacities': capacities,
        'preloaded_vdp_banks': preloaded_banks,
        'early_type20_vdp_bank': {
            'base': EARLY_TYPE20_FRAME_BANK[0],
            'tile_count': EARLY_TYPE20_FRAME_BANK[1],
        },
        'vdp_tile_end': max(vdp_bases[object_type] + capacities[object_type]
                            for object_type in OBJECTS),
        'rom_tile_count': tile_count,
        'rom_bytes': len(blob),
        'observed_frame_quality': quality,
        'total_quality': {
            'exact_rgb_pixels': sum(item['exact_rgb_pixels'] for item in quality),
            'opaque_pixels': sum(item['opaque_pixels'] for item in quality),
            'exact_rgb_percent': round(100 * sum(
                item['exact_rgb_pixels'] for item in quality) /
                sum(item['opaque_pixels'] for item in quality), 2),
            'mean_absolute_rgb_error_8bit': round(sum(
                item['mean_absolute_rgb_error_8bit'] * item['opaque_pixels']
                for item in quality) /
                sum(item['opaque_pixels'] for item in quality), 3),
        },
    }
    (args.output_dir / 'report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {tiles_path}: {tile_count} ROM tiles; '
          f'active VDP banks end at {report["vdp_tile_end"]}; '
          f'{report["total_quality"]["exact_rgb_percent"]}% exact actor pixels.')


if __name__ == '__main__':
    main()
