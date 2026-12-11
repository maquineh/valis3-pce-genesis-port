#!/usr/bin/env python3
"""Adapt extracted STG1A event sprites to the four existing MD CRAM lines.

The packer preserves visible room/HUD colors and the player palette. When
unused CRAM slots can improve an event, it fills them and splits that sprite
across palette-line layers within the Mega Drive's 64-color limit.
"""
import argparse
from itertools import combinations
import json
import struct
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from pce2md import pce_color_to_md
from pack_stage_state import load, pack_sprite
from pack_state_window import used_colors_by_line
from render_pce_state import word
from extract_stg1a_event_objects import (
    EXTRA_ANIMATIONS, OBJECT_TYPES, RECORD_BASE, RECORD_SIZE, STATE,
    animation_sequence,
    decode_frame,
)

GFX = ROOT / 'game/res/gfx'
STATE_PACK = GFX / 'stage1a_state.json'
TYPE18_PALETTE = 'stage1a_room1_type18_pal.bin'
ROOM_OBJECTS = {0: (), 1: (17, 16, 18), 2: (22, 19, 20), 3: ()}
ROOM_INSTANCES = {
    0: [],
    1: [
        {'object_type': 17, 'slot': 7, 'raw_type_argument': '91',
         'x': '87', 'y': '0D', 'class_high_bit_set': True,
         'source': 'room event handler $6E46'},
        {'object_type': 16, 'slot': 6, 'class_high_bit_set': True,
         'source': 'full outer loop $42D8, update 2',
         'world_x_pixels': 2296, 'world_y_pixels': 144},
        {'object_type': 18, 'slot': 6, 'class_high_bit_set': False,
         'source': 'full outer loop $42D8, update 216',
         'world_x_pixels': 2232, 'world_y_pixels': 32},
    ],
    2: [
        {'object_type': 22, 'slot': 5, 'raw_type_argument': '16',
         'x': 'A4', 'y': '02', 'class_high_bit_set': False},
        {'object_type': 19, 'slot': 6, 'raw_type_argument': '13',
         'x': 'AA', 'y': '02', 'class_high_bit_set': False},
        {'object_type': 20, 'slot': 7, 'raw_type_argument': '14',
         'x': 'AA', 'y': '12', 'class_high_bit_set': False},
    ],
    3: [],
}


def md_rgb(color):
    return ((color >> 1) & 7, (color >> 5) & 7, (color >> 9) & 7)


def color_map(source_colors, palette, frequencies):
    best = None
    for line in range(4):
        slots = palette[line * 16:(line + 1) * 16]
        mapping = [0] * 16
        exact_pixels = 0
        squared_error = 0
        for index in range(1, 16):
            color = source_colors[index]
            src_rgb = md_rgb(color)
            slot = min(range(1, 16), key=lambda n: (
                sum((a - b) ** 2 for a, b in zip(src_rgb, md_rgb(slots[n]))), n))
            mapping[index] = slot
            err = sum((a - b) ** 2 for a, b in
                      zip(src_rgb, md_rgb(slots[slot])))
            squared_error += err * frequencies[index]
            if slots[slot] == color:
                exact_pixels += frequencies[index]
        candidate = (squared_error, -exact_pixels, line, mapping)
        if best is None or candidate[:3] < best[:3]:
            best = candidate
    return best


def visible_room1_background_slots(tiles, plane_a, plane_b):
    """Read the static H40 composition, including Plane B's Y offset."""
    def pixel(entry, x, y):
        if entry & 0x0800:
            x = 7 - x
        if entry & 0x1000:
            y = 7 - y
        byte = tiles[(entry & 0x07FF) * 32 + y * 4 + x // 2]
        return (byte & 15) if x & 1 else byte >> 4

    visible = [set() for _ in range(4)]
    for y in range(240):
        hud_y = y - 16
        for x in range(320):
            a = plane_a[y // 8 * 40 + x // 8]
            a_color = pixel(a, x % 8, y % 8)
            b = plane_b[hud_y // 8 * 40 + x // 8] if 0 <= hud_y < 32 else 0
            b_color = pixel(b, x % 8, hud_y % 8) if 0 <= hud_y < 32 else 0
            if b_color and (not a_color or (b & 0x8000 and not a & 0x8000)):
                visible[(b >> 13) & 3].add(b_color)
            elif a_color:
                visible[(a >> 13) & 3].add(a_color)
    return visible


def room_background_palette_slots(room):
    """Return slots used by a room BAT/HUD and its resident early script maps."""
    tile_base = event_tile_base()
    tiles = bytearray(2048 * 32)
    resources = [
        (0, GFX / 'stage1a_state_tiles.bin'),
        (644, GFX / 'stage1a_state_actors.bin'),
        (tile_base - 1, None),
    ]
    script_meta_path = GFX / 'stage1a_room2_script.json'
    script_maps_path = GFX / 'stage1a_room2_script_maps.bin'
    if room == 2 and script_meta_path.is_file() and script_maps_path.is_file():
        script_meta = json.loads(script_meta_path.read_text(encoding='utf-8'))
        resources.append((int(script_meta['new_tile_base']),
                          GFX / 'stage1a_room2_script_tiles.bin'))
    for base, path in resources:
        if path is None:
            continue
        data = path.read_bytes()
        if len(data) % 32 or base * 32 + len(data) > len(tiles):
            raise ValueError(f'malformed tile resource: {path}')
        tiles[base * 32:base * 32 + len(data)] = data

    screens = []
    for name in (f'stage1a_room{room}_map.bin',
                 f'stage1a_room{room}_hud.bin'):
        data = (GFX / name).read_bytes()
        if len(data) % 2:
            raise ValueError(f'malformed plane map: {name}')
        if room == 1:
            screens.append([value for value, in struct.iter_unpack('>H', data)])
            continue
        screens.append([
            (word & 0x07FF, (word >> 13) & 3)
            for (word,) in struct.iter_unpack('>H', data)
        ])
    if room == 1:
        return visible_room1_background_slots(tiles, *screens)
    if room == 2 and script_meta_path.is_file() and script_maps_path.is_file():
        script_meta = json.loads(script_meta_path.read_text(encoding='utf-8'))
        map_count_total = int(script_meta['map_count'])
        map_bytes = int(script_meta['map_bytes']) // map_count_total
        map_count = int(script_meta['palette_switch_map_index'])
        script_maps = script_maps_path.read_bytes()
        if len(script_maps) != map_bytes * map_count_total:
            raise ValueError('room-2 script map data does not match its report')
        for index in range(map_count):
            data = script_maps[index * map_bytes:(index + 1) * map_bytes]
            screens.append([
                (word & 0x07FF, (word >> 13) & 3)
                for (word,) in struct.iter_unpack('>H', data)
            ])
    return used_colors_by_line(screens, tiles)


def assign_room1_event_colors(palette, objects, background, player_slots):
    """Give Type 16 one line and keep Type 17 primarily on line 2."""
    used = [set(slots) for slots in background]
    used[3].update(player_slots)
    result = {}
    for kind, preferred in ((16, 1), (17, 2)):
        obj = next(item for item in objects if item['object_type'] == kind)
        lines, slots = [preferred] * 16, [0] * 16
        for index, _ in obj['frequencies'].most_common():
            color = obj['source_colors'][index]
            other_lines = (0, 3, 1) if kind == 17 else ()
            occupied = [(line, slot) for line in (preferred, *other_lines)
                        for slot in sorted(used[line]) if palette[line * 16 + slot] == color]
            free = [(line, slot) for line in (preferred, *other_lines)
                    for slot in range(1, 16) if slot not in used[line]]
            available = ([pair for pair in occupied if pair[0] == preferred] +
                         [pair for pair in free if pair[0] == preferred] + occupied + free)
            if not available:
                raise ValueError(f'no exact CRAM slot for area 2 Type {kind} color {color:03x}')
            line, slot = available[0]
            palette[line * 16 + slot] = color
            used[line].add(slot)
            lines[index], slots[index] = line, slot
        result[kind] = (preferred, slots, lines)
    return result


def optimize_unused_palette_lines(source_colors, palette, frequencies,
                                  background_used, player_used_slots,
                                  reserved_slots_by_line=None):
    """Assign event colors to CRAM entries unused by the room and player."""
    reserved_slots_by_line = reserved_slots_by_line or [set() for _ in range(4)]
    free_slots_by_line = {
        line: sorted(set(range(1, 16)) -
                     (set(background_used[line]) |
                      (set(player_used_slots) if line == 3 else set()) |
                      set(reserved_slots_by_line[line])))
        for line in range(4)
    }
    free_slots = [(line, slot) for line in range(4)
                  for slot in free_slots_by_line[line]]
    if not free_slots:
        return None

    free_set = set(free_slots)
    fixed_colors = {
        palette[line * 16 + slot]
        for line in range(4) for slot in range(1, 16)
        if (line, slot) not in free_set
    }
    candidates = []
    for index in sorted(frequencies):
        color = source_colors[index]
        if color not in fixed_colors and color not in candidates:
            candidates.append(color)
    if not candidates:
        return None

    replacement_count = min(len(free_slots), len(candidates))
    best = None
    for chosen in combinations(candidates, replacement_count):
        candidate_palette = palette[:]
        assigned = dict(zip(free_slots, chosen))
        for (line, slot), color in assigned.items():
            candidate_palette[line * 16 + slot] = color
        for (line, slot) in free_slots[replacement_count:]:
            candidate_palette[line * 16 + slot] = 0

        mapping_slots = [0] * 16
        mapping_lines = [3] * 16
        squared_error = 0
        exact_pixels = 0
        for index in range(1, 16):
            source_rgb = md_rgb(source_colors[index])
            line, slot = min(
                ((line, slot) for line in range(4)
                 for slot in range(1, 16)),
                key=lambda candidate: (
                    sum((a - b) ** 2 for a, b in zip(
                        source_rgb,
                        md_rgb(candidate_palette[candidate[0] * 16 +
                                                  candidate[1]]))),
                    candidate[0], candidate[1]))
            mapping_slots[index] = slot
            mapping_lines[index] = line
            error = sum((a - b) ** 2 for a, b in
                        zip(source_rgb, md_rgb(
                            candidate_palette[line * 16 + slot])))
            squared_error += error * frequencies[index]
            if candidate_palette[line * 16 + slot] == source_colors[index]:
                exact_pixels += frequencies[index]

        key = (squared_error, -exact_pixels, chosen)
        if best is None or key < best[0]:
            best = (key, candidate_palette, mapping_slots, mapping_lines,
                    assigned, exact_pixels)

    return {
        'error': best[0][0],
        'exact_pixels': best[5],
        'palette': best[1],
        'mapping_slots': best[2],
        'mapping_lines': best[3],
        'assigned': best[4],
        'free_slots_by_line': free_slots_by_line,
        'player_used_slots': sorted(player_used_slots),
        'background_used_slots': [sorted(slots)
                                  for slots in background_used],
        'reserved_event_slots': [sorted(slots)
                                 for slots in reserved_slots_by_line],
    }


def stage1a_player_palette_slots():
    actor_path = GFX / 'stage1a_state_actors.bin'
    actor_data = actor_path.read_bytes()
    if len(actor_data) % 32:
        raise ValueError(f'malformed player tile data: {actor_path}')
    return {index for byte in actor_data
            for index in (byte >> 4, byte & 15) if index}


def frame_chunks(width, height, tile_base):
    chunks = []
    offset = 0
    for top in range(0, height, 32):
        chunk_h = min(32, height - top)
        for left in range(0, width, 32):
            chunk_w = min(32, width - left)
            tiles = (chunk_w // 8) * (chunk_h // 8)
            chunks.append({
                'x': left, 'y': top,
                'width': chunk_w, 'height': chunk_h,
                'width_tiles': chunk_w // 8,
                'height_tiles': chunk_h // 8,
                'tile_base': tile_base + offset,
                'tile_count': tiles,
            })
            offset += tiles
    return chunks, offset


def pack_trimmed_layer(canvas, tile_base, palette):
    """Keep only tile rows and columns that contain pixels in each sprite."""
    parts, _ = frame_chunks(len(canvas[0]), len(canvas), tile_base)
    packed = bytearray()
    chunks = []
    for part in parts:
        x, y, width, height = (part['x'], part['y'], part['width'], part['height'])
        tiles = [(dx // 8, dy // 8) for dy in range(height) for dx in range(width)
                 if canvas[y + dy][x + dx]]
        if not tiles:
            continue
        left = x + 8 * min(tx for tx, _ in tiles)
        top = y + 8 * min(ty for _, ty in tiles)
        right = x + 8 * (1 + max(tx for tx, _ in tiles))
        bottom = y + 8 * (1 + max(ty for _, ty in tiles))
        data = pack_sprite([row[left:right] for row in canvas[top:bottom]])
        chunks.append({'x': left, 'y': top, 'width': right - left,
                       'height': bottom - top, 'width_tiles': (right - left) // 8,
                       'height_tiles': (bottom - top) // 8, 'tile_base': tile_base + len(packed) // 32,
                       'tile_count': len(data) // 32, 'palette': palette})
        packed.extend(data)
    return chunks, packed


def compare_images(source_image, indexed, mapping, palette, line,
                   mapping_lines=None):
    target = Image.new('RGBA', source_image.size, (0, 0, 0, 0))
    src_pixels, dst_pixels = source_image.load(), target.load()
    exact = 0
    absolute_error = 0
    opaque = 0
    for y, row in enumerate(indexed):
        for x, source_index in enumerate(row):
            if not source_index:
                continue
            source_rgb = src_pixels[x, y][:3]
            target_line = (mapping_lines[source_index]
                           if mapping_lines is not None else line)
            target_word = palette[target_line * 16 + mapping[source_index]]
            target_rgb = tuple(component * 255 // 7
                               for component in md_rgb(target_word))
            dst_pixels[x, y] = (*target_rgb, 255)
            opaque += 1
            exact += source_rgb == target_rgb
            absolute_error += sum(abs(a - b) for a, b in
                                  zip(source_rgb, target_rgb))
    return target, {'opaque_pixels': opaque, 'exact_rgb_pixels': exact,
                    'exact_rgb_percent': round(100 * exact / opaque, 2),
                    'mean_absolute_rgb_error_8bit': round(
                        absolute_error / (opaque * 3), 3)}


def comparison_panel(source_image, target_image, object_type, frame,
                     horizontal_flip=False):
    if horizontal_flip:
        source_image = source_image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        target_image = target_image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    scale = 2
    source = source_image.resize((source_image.width * scale,
                                  source_image.height * scale),
                                 Image.Resampling.NEAREST)
    target = target_image.resize((target_image.width * scale,
                                  target_image.height * scale),
                                 Image.Resampling.NEAREST)
    panel_w = max(source.width, target.width)
    panel_h = max(source.height, target.height)
    panel = Image.new('RGB', (panel_w * 2 + 32, panel_h + 34), (28, 31, 38))
    draw = ImageDraw.Draw(panel)
    draw.text((8, 4), f'PCE {object_type}/{frame:02X}',
              fill=(235, 235, 235))
    draw.text((panel_w + 24, 4), 'MD mapped',
              fill=(235, 235, 235))
    panel.paste(source, (8, 24), source)
    panel.paste(target, (panel_w + 24, 24), target)
    return panel


def event_tile_base():
    state_pack = json.loads(STATE_PACK.read_text(encoding='utf-8'))
    return int(state_pack['vdp_tiles_used_with_blank'])


def emit_game_assets(reports, output_dir, tile_base):
    """Copy the packed room blobs and generate C-side frame/chunk metadata."""
    chunks = []
    frames = []
    steps = []
    sequences = []
    seen_sequences = set()
    tile_counts = {item['room']: item['sprite_tile_count']
                   for item in reports}

    for room in reports:
        if room['sprite_tile_count']:
            source = output_dir / f"room{room['room']}_tiles.bin"
            target = GFX / f"stage1a_room{room['room']}_event_tiles.bin"
            target.write_bytes(source.read_bytes())
        for obj in room['objects']:
            for animation in obj['source_animation_sequences']:
                key = (obj['object_type'], animation['animation_id'])
                if key in seen_sequences:
                    continue
                first_step = len(steps)
                for step in animation['steps']:
                    steps.append((obj['object_type'], step['frame'],
                                  step['duration_source_updates']))
                sequences.append((obj['object_type'], animation['animation_id'],
                                  first_step, len(steps) - first_step))
                seen_sequences.add(key)
            for frame in obj['frames']:
                first = len(chunks)
                for chunk in frame['chunks']:
                    chunks.append((chunk['tile_base'] - tile_base,
                                   chunk['x'], chunk['y'],
                                   chunk['width'], chunk['height'],
                                   chunk['palette']))
                frames.append((room['room'], obj['object_type'], frame['id'],
                               obj['md_palette_line'],
                               int(obj['source_horizontal_flip']), first,
                               frame['chunks'] and len(frame['chunks']) or 0,
                               frame['dimensions'][0], frame['dimensions'][1],
                               frame['origin_from_object_anchor'][0],
                               frame['origin_from_object_anchor'][1]))

    room1 = next(room for room in reports if room['room'] == 1)
    type18 = next(obj for obj in room1['objects'] if obj['object_type'] == 18)
    type18_chunks = [chunk for frame in type18['frames'] for chunk in frame['chunks']]
    type18_base = min(chunk['tile_base'] for chunk in type18_chunks)
    type18_end = max(chunk['tile_base'] + chunk['tile_count'] for chunk in type18_chunks)
    lines = [
        '#ifndef VALIS3_STAGE1A_EVENT_ASSETS_H',
        '#define VALIS3_STAGE1A_EVENT_ASSETS_H',
        '',
        '/* Generated by tools/pack_stg1a_event_objects_md.py. */',
        f'#define STAGE1A_EVENT_TILE_BASE {tile_base}',
        f'#define STAGE1A_EVENT_FRAME_COUNT {len(frames)}',
        f'#define STAGE1A_EVENT_CHUNK_COUNT {len(chunks)}',
        f'#define STAGE1A_EVENT_STEP_COUNT {len(steps)}',
        f'#define STAGE1A_EVENT_SEQUENCE_COUNT {len(sequences)}',
        f'#define STAGE1A_ROOM1_EVENT_TILE_COUNT {tile_counts.get(1, 0)}',
        f'#define STAGE1A_ROOM1_TYPE18_TILE_BASE {type18_base}',
        f'#define STAGE1A_ROOM1_TYPE18_TILE_COUNT {type18_end - type18_base}',
        f'#define STAGE1A_ROOM2_EVENT_TILE_COUNT {tile_counts.get(2, 0)}',
        '',
        'typedef struct {',
        '  u16 tile_offset;',
        '  s16 x, y;',
        '  u8 width, height;',
        '  u8 palette;',
        '} Stage1AEventChunk;',
        '',
        'typedef struct {',
        '  u8 room, object_type, frame, palette, horizontal_flip;',
        '  u8 first_chunk, chunk_count, width, height;',
        '  s16 origin_x, origin_y;',
        '} Stage1AEventFrame;',
        '',
        'typedef struct {',
        '  u8 object_type, frame, duration_source_updates;',
        '} Stage1AEventStep;',
        '',
        'typedef struct {',
        '  u8 object_type, animation_id, first_step, step_count;',
        '} Stage1AEventSequence;',
        '',
        'static const Stage1AEventChunk stage1a_event_chunks[STAGE1A_EVENT_CHUNK_COUNT] = {',
    ]
    lines.extend('  {%d, %d, %d, %d, %d, %d},' % row for row in chunks)
    lines += [
        '};',
        '',
        'static const Stage1AEventFrame stage1a_event_frames[STAGE1A_EVENT_FRAME_COUNT] = {',
    ]
    lines.extend('  {%d, %d, %d, %d, %d, %d, %d, %d, %d, %d, %d},' % row
                 for row in frames)
    lines += [
        '};',
        '',
        'static const Stage1AEventStep stage1a_event_steps[STAGE1A_EVENT_STEP_COUNT] = {',
    ]
    lines.extend('  {%d, %d, %d},' % row for row in steps)
    lines += [
        '};',
        '',
        'static const Stage1AEventSequence stage1a_event_sequences[STAGE1A_EVENT_SEQUENCE_COUNT] = {',
    ]
    lines.extend('  {%d, %d, %d, %d},' % row for row in sequences)
    lines += ['};', '', '#endif', '']
    (ROOT / 'game/src/stage1a_event_assets.h').write_text(
        '\n'.join(lines), encoding='utf-8')


def compact_room1_event_chunks(reports, output_dir, tile_base):
    """Share byte-identical whole sprite chunks in physical STG1A area 2.

    Chunk geometry is part of the key so every SAT entry still reads a
    contiguous Mega Drive sprite rectangle. Palette selection stays in the
    chunk descriptor and therefore does not prevent sharing pattern data.
    """
    room = next(item for item in reports if item['room'] == 1)
    blob_path = output_dir / 'room1_tiles.bin'
    source = blob_path.read_bytes()
    if len(source) % 32:
        raise ValueError('room 1 event blob is not a whole number of tiles')

    packed = bytearray()
    shared_chunks = {}
    source_tiles = len(source) // 32
    chunk_references = 0
    referenced_tiles = 0
    for obj in room['objects']:
        for frame in obj['frames']:
            for chunk in frame['chunks']:
                old_offset = chunk['tile_base'] - tile_base
                byte_count = chunk['tile_count'] * 32
                start = old_offset * 32
                block = source[start:start + byte_count]
                if (old_offset < 0 or len(block) != byte_count or
                        byte_count == 0):
                    raise ValueError(
                        f"invalid room 1 chunk range at tile {old_offset}")
                key = (chunk['width'], chunk['height'], block)
                if key not in shared_chunks:
                    shared_chunks[key] = len(packed) // 32
                    packed.extend(block)
                chunk['tile_base'] = tile_base + shared_chunks[key]
                chunk_references += 1
                referenced_tiles += chunk['tile_count']

            frame['packed_tile_count'] = sum(
                chunk['tile_count'] for chunk in frame['chunks'])
            if frame['chunks']:
                frame['tile_base'] = frame['chunks'][0]['tile_base']
                frame['tile_offset_in_event_blob'] = (
                    frame['tile_base'] - tile_base)
            frame['layer_tile_ranges'] = [
                {
                    'palette_line': chunk['palette'],
                    'tile_offset_in_event_blob': chunk['tile_base'] - tile_base,
                    'tile_count': chunk['tile_count'],
                    'chunk': [chunk['x'], chunk['y'], chunk['width'],
                              chunk['height']],
                }
                for chunk in frame['chunks']
            ]

    room['sprite_tile_count'] = len(packed) // 32
    room['combined_vdp_tile_count'] = tile_base + room['sprite_tile_count']
    room['tile_chunk_deduplication'] = {
        'method': 'byte-identical whole chunks with matching width and height',
        'source_tiles': source_tiles,
        'unique_tiles': room['sprite_tile_count'],
        'tiles_saved': source_tiles - room['sprite_tile_count'],
        'chunk_references': chunk_references,
        'referenced_tiles_before_deduplication': referenced_tiles,
    }
    blob_path.write_bytes(packed)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state', type=Path, default=STATE)
    ap.add_argument('--output', type=Path,
                    default=ROOT / 'build/stg1a-review-20261203/event-objects/md-adaptation')
    ap.add_argument('--emit-game-assets', action='store_true',
                    help='copy event tile blobs to game/res/gfx and generate the C metadata header')
    args = ap.parse_args()
    source = load(args.state)
    cdram, vram = source['CDRAM'], source['VRAM']
    if cdram[0xA000:0xA005] != b'STG1A':
        raise ValueError('expected an STG1A state')
    tile_base = event_tile_base()
    args.output.mkdir(parents=True, exist_ok=True)

    objects = []
    for object_type in OBJECT_TYPES:
        record = cdram[RECORD_BASE + object_type * RECORD_SIZE:
                       RECORD_BASE + (object_type + 1) * RECORD_SIZE]
        object_class, state_byte, animation, pce_palette = record[:4]
        animation_records = []
        for animation_id in (animation, *EXTRA_ANIMATIONS.get(object_type, ())):
            animation_pointer, sequence = animation_sequence(cdram, animation_id)
            animation_records.append({
                'animation_id': animation_id,
                'pointer': animation_pointer,
                'sequence': sequence,
            })
        animation_pointer = animation_records[0]['pointer']
        sequence = animation_records[0]['sequence']
        frames = list(dict.fromkeys(
            frame for animation_record in animation_records
            for frame, _duration in animation_record['sequence']))
        decoded = {}
        frequencies = Counter()
        for frame in frames:
            image, indexed, descriptor, parts, origin = decode_frame(
                cdram, vram, frame, pce_palette)
            decoded[frame] = (image, indexed, descriptor, parts, origin)
            frequencies.update(value for row in indexed for value in row if value)

        source_colors = [pce_color_to_md(word(cdram,
                          0xA464 + (pce_palette * 16 + i) * 2))
                         for i in range(16)]
        objects.append({
            'object_type': object_type,
            'class_id': object_class,
            'initial_state_byte': state_byte,
            'animation_id': animation,
            'animation_pointer': f'{animation_pointer:04X}',
            'pce_palette_id': pce_palette,
            'sequence': sequence,
            'animation_sequences': animation_records,
            'frames': frames,
            'source_colors': source_colors,
            'frequencies': frequencies,
            'decoded': decoded,
        })

    player_palette_slots = stage1a_player_palette_slots()
    reports = []
    palette_outputs = {}
    for room in range(4):
        palette_data = (GFX / f'stage1a_room{room}_pal.bin').read_bytes()
        if len(palette_data) != 130:
            raise ValueError(f'room {room}: invalid palette resource')
        palette = list(struct.unpack_from('>64H', palette_data, 2))
        source_palette = palette[:]
        packed = bytearray()
        room_objects = []
        comparison_entries = []
        room_palette_optimization = None
        background_used = (room_background_palette_slots(room)
                           if room in (1, 2) else [set() for _ in range(4)])
        exact_mappings = {}
        if room == 1:
            exact_mappings = assign_room1_event_colors(palette, objects, background_used,
                                                        player_palette_slots)
            palette_outputs[room] = palette_data[:2] + struct.pack('>64H', *palette)
            room_palette_optimization = {
                'strategy': 'reuse-slots-hidden-by-the-fixed-foreground',
                'background_used_slots': [sorted(slots) for slots in background_used],
                'player_used_slots_on_line3': sorted(player_palette_slots),
            }
        for obj in objects:
            if obj['object_type'] not in ROOM_OBJECTS[room]:
                continue
            instance = next(item for item in ROOM_INSTANCES[room]
                            if item['object_type'] == obj['object_type'])
            if obj['object_type'] == 18:
                # The transform retires both original event sprites. Reuse
                # three colors that the background, HUD and player never use.
                slots = (11, 12, 13)
                assert set(slots).isdisjoint(background_used[3] | player_palette_slots)
                colors = [obj['source_colors'][slot] for slot in slots]
                first = 3 * 16 + slots[0]
                palette[first:first + len(slots)] = colors
                # The European BIOS header uses a byte offset into its cache.
                (args.output / TYPE18_PALETTE).write_bytes(
                    struct.pack('>BB3H', first * 2, len(slots) - 1, *colors))
            source_horizontal_flip = bool(instance['class_high_bit_set'])
            error, neg_exact, line, mapping = color_map(
                obj['source_colors'], palette, obj['frequencies'])
            baseline_error, baseline_neg_exact, baseline_line = (
                error, neg_exact, line)
            mapping_lines = [line] * 16
            object_palette_optimization = None
            shared_palette_object = next((previous for previous in room_objects
                if previous['pce_palette_id'] == obj['pce_palette_id']), None)
            if shared_palette_object:
                # Identical PCE palette IDs must share the same MD mapping;
                # otherwise the second sprite would reinterpret colors already
                # assigned by the first sprite's 64-color allocation.
                line = shared_palette_object['md_palette_line']
                mapping = shared_palette_object['source_index_to_md_slot']
                mapping_lines = shared_palette_object['source_index_to_md_line']
                error, exact_pixels = 0, 0
                for index, frequency in obj['frequencies'].items():
                    target_line = mapping_lines[index]
                    target_slot = mapping[index]
                    target_color = palette[target_line * 16 + target_slot]
                    squared = sum((a - b) ** 2 for a, b in zip(
                        md_rgb(obj['source_colors'][index]),
                        md_rgb(target_color)))
                    error += squared * frequency
                    if target_color == obj['source_colors'][index]:
                        exact_pixels += frequency
                neg_exact = -exact_pixels
            if not shared_palette_object and room == 2 and obj['object_type'] == 22:
                reserved_event_slots = [set() for _ in range(4)]
                for other in objects:
                    if other['object_type'] not in (19, 20):
                        continue
                    (_other_error, _other_neg_exact, other_line,
                     other_mapping) = color_map(
                        other['source_colors'], source_palette,
                        other['frequencies'])
                    for index in other['frequencies']:
                        reserved_event_slots[other_line].add(
                            other_mapping[index])
                # Preserve mappings already assigned to preceding objects in
                # this room as well as the source-palette baseline of later
                # objects. This prevents one adapted sprite recoloring another.
                for previous in room_objects:
                    previous_source = next(other for other in objects
                        if other['object_type'] == previous['object_type'])
                    for index, slot in enumerate(
                            previous['source_index_to_md_slot']):
                        if index in previous_source['frequencies']:
                            line_for_index = previous[
                                'source_index_to_md_line'][index]
                            reserved_event_slots[line_for_index].add(slot)
                optimized = optimize_unused_palette_lines(
                    obj['source_colors'], palette, obj['frequencies'],
                    background_used, player_palette_slots,
                    reserved_event_slots)
                if optimized and (optimized['error'],
                                  -optimized['exact_pixels']) < (
                                      baseline_error, baseline_neg_exact):
                    original_palette = palette[:]
                    palette = optimized['palette']
                    error = optimized['error']
                    neg_exact = -optimized['exact_pixels']
                    mapping = optimized['mapping_slots']
                    mapping_lines = optimized['mapping_lines']
                    assigned = optimized['assigned']
                    object_palette_optimization = {
                        'strategy': 'reuse-room-player-and-other-event-unused-cram-slots',
                        'free_slots_by_palette_line': {
                            str(slot_line): slots for slot_line, slots in
                            optimized['free_slots_by_line'].items()},
                        'background_used_slots': optimized[
                            'background_used_slots'],
                        'player_used_slots_on_line3': optimized[
                            'player_used_slots'],
                        'reserved_event_slots': optimized[
                            'reserved_event_slots'],
                        'reassigned_slots': [
                            {
                                'line': slot_line,
                                'slot': slot,
                                'before': f'{original_palette[slot_line * 16 + slot]:03X}',
                                'after': f'{color:03X}',
                            }
                            for (slot_line, slot), color in assigned.items()],
                        'squared_error_before': baseline_error,
                        'squared_error_after': error,
                        'exact_pixels_before': -baseline_neg_exact,
                        'exact_pixels_after': -neg_exact,
                    }
                    room_palette_optimization = object_palette_optimization
                    palette_outputs[room] = palette_data[:2] + struct.pack(
                        '>64H', *palette)
            if obj['object_type'] in exact_mappings:
                line, mapping, mapping_lines = exact_mappings[obj['object_type']]
                error, neg_exact = 0, -sum(obj['frequencies'].values())
            exact_pixels = -neg_exact
            total_pixels = sum(obj['frequencies'].values())
            frame_rows = []
            exact_rgb_pixels = 0
            total_rgb_error = 0
            compared_pixels = 0
            object_used_lines = set()
            for frame in obj['frames']:
                image, indexed, descriptor, parts, origin = obj['decoded'][frame]
                width, height = len(indexed[0]), len(indexed)
                frame_chunks_out = []
                layer_tile_ranges = []
                frame_tile_count = 0
                target_image, visual_compare = compare_images(
                    image, indexed, mapping, palette, line, mapping_lines)
                active_lines = sorted({mapping_lines[value]
                                       for row in indexed for value in row
                                       if value})
                for layer_line in active_lines:
                    remapped = [[mapping[value] if value and
                                 mapping_lines[value] == layer_line else 0
                                 for value in row] for row in indexed]
                    tile_base_rel = len(packed) // 32
                    if obj['object_type'] in (16, 17):
                        chunks, frame_data = pack_trimmed_layer(
                            remapped, tile_base + tile_base_rel, layer_line)
                        frame_chunks_out.extend(chunks)
                    else:
                        frame_data = pack_sprite(remapped)
                        chunks, chunk_tiles = frame_chunks(width, height, tile_base + tile_base_rel)
                        if chunk_tiles * 32 != len(frame_data):
                            raise ValueError(f'object {obj["object_type"]} frame {frame:02X}: chunk layout mismatch')
                        for chunk in chunks:
                            if any(any(remapped[y][chunk['x']:chunk['x'] + chunk['width']])
                                   for y in range(chunk['y'], chunk['y'] + chunk['height'])):
                                chunk['palette'] = layer_line
                                frame_chunks_out.append(chunk)
                    packed.extend(frame_data)
                    frame_tile_count += len(frame_data) // 32
                    layer_tile_ranges.append({
                        'palette_line': layer_line,
                        'tile_offset_in_event_blob': tile_base_rel,
                        'tile_count': len(frame_data) // 32,
                    })
                object_used_lines.update(active_lines)
                comparison_entries.append(comparison_panel(
                    image, target_image, obj['object_type'], frame,
                    source_horizontal_flip))
                exact_rgb_pixels += visual_compare['exact_rgb_pixels']
                compared_pixels += visual_compare['opaque_pixels']
                total_rgb_error += (visual_compare['mean_absolute_rgb_error_8bit'] *
                                    visual_compare['opaque_pixels'] * 3)
                frame_rows.append({
                    'id': frame,
                    'descriptor': f'{descriptor:04X}',
                    'tile_base': frame_chunks_out[0]['tile_base'],
                    'tile_offset_in_event_blob': frame_chunks_out[0]['tile_base'] - tile_base,
                    'tile_count': frame_tile_count,
                    'layer_tile_ranges': layer_tile_ranges,
                    'palette_lines_used': active_lines,
                    'dimensions': [width, height],
                    'origin_from_object_anchor': origin,
                    'source_horizontal_flip': source_horizontal_flip,
                    'chunks': frame_chunks_out,
                    'pce_to_md_pixel_comparison': visual_compare,
                })
            room_objects.append({
                'object_type': obj['object_type'],
                'class_id': obj['class_id'],
                'initial_state_byte': obj['initial_state_byte'],
                'animation_id': obj['animation_id'],
                'pce_palette_id': obj['pce_palette_id'],
                'source_horizontal_flip': source_horizontal_flip,
                'source_animation_steps': [
                    {'frame': frame, 'duration_source_updates': duration}
                    for frame, duration in obj['sequence']],
                'source_animation_sequences': [
                    {
                        'animation_id': animation_record['animation_id'],
                        'animation_pointer': f'{animation_record["pointer"]:04X}',
                        'steps': [
                            {'frame': frame,
                             'duration_source_updates': duration}
                            for frame, duration in animation_record['sequence']],
                    }
                    for animation_record in obj['animation_sequences']],
                'source_runtime_instance': instance,
                'md_palette_line': line,
                'source_index_to_md_slot': mapping,
                'source_index_to_md_line': mapping_lines,
                'palette_allocation': 'per-source-index',
                'md_palette_lines_used': sorted(object_used_lines),
                'opaque_pixels': total_pixels,
                'exact_color_pixels': exact_pixels,
                'exact_color_percent': round(100 * exact_pixels / total_pixels, 2),
                'mean_squared_rgb_error_3bit': round(error / total_pixels, 4),
                'combined_exact_rgb_pixels': exact_rgb_pixels,
                'combined_exact_rgb_percent': round(
                    100 * exact_rgb_pixels / compared_pixels, 2),
                'combined_mean_absolute_rgb_error_8bit': round(
                    total_rgb_error / (compared_pixels * 3), 3),
                'palette_optimization': object_palette_optimization,
                'frames': frame_rows,
            })
        tile_count = len(packed) // 32
        (args.output / f'room{room}_tiles.bin').write_bytes(packed)
        if comparison_entries:
            columns = 2
            cell_w = max(image.width for image in comparison_entries)
            cell_h = max(image.height for image in comparison_entries)
            atlas = Image.new('RGB',
                              (columns * cell_w,
                               ((len(comparison_entries) + 1) // columns) * cell_h),
                              (28, 31, 38))
            for i, image in enumerate(comparison_entries):
                atlas.paste(image, ((i % columns) * cell_w,
                                    (i // columns) * cell_h))
            atlas.save(args.output / f'room{room}_frame_comparison.png')
        reports.append({
            'room': room,
            'palette_source': f'game/res/gfx/stage1a_room{room}_pal.bin',
            'palette_lines_used': sorted({line for obj in room_objects
                for line in obj['md_palette_lines_used']}),
            'source_runtime_instances': ROOM_INSTANCES[room],
            'source_coordinate_evidence': 'Scripted objects use event bytes that initialize 12.4 fixed-point coordinates (X arrays $2569/$2582, Y arrays $2537/$2550); Type 16 is observed in slot 22 after full-loop update 2. SAT-derived anchors are confirmed through source draw routine $5B96.',
            'frame_comparison': (f'room{room}_frame_comparison.png'
                                 if comparison_entries else None),
            'vdp_tile_base': tile_base,
            'palette_optimization': room_palette_optimization,
            'objects': room_objects,
            'sprite_tile_count': tile_count,
            'combined_vdp_tile_count': tile_base + tile_count,
        })

    compact_room1_event_chunks(reports, args.output, tile_base)

    report = {
        'state': str(args.state),
        'source_sprite_palettes': 'CDRAM +$A464 (palette 5 matches live save CRAM)',
        'objective': 'preserve visible background and HUD colors and every player color; reuse available CRAM entries for event sprites',
        'md_profile': {'width': 320, 'height': 240, 'palette_lines': 4,
                       'colors_per_line': 16, 'total_cram_entries': 64,
                       'background_and_hud_lines': [0, 1, 2],
                       'player_line': 3},
        'rooms': reports,
        'limitations': [
            'Observed room objects are adapted; unobserved object slots and stage transitions are not represented.',
            'The full gameplay loop, enemy intent, combat, damage and collision remain unvalidated.'
        ],
    }
    (args.output / 'report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if args.emit_game_assets:
        emit_game_assets(reports, args.output, tile_base)
        (GFX / TYPE18_PALETTE).write_bytes((args.output / TYPE18_PALETTE).read_bytes())
        for room, palette_data in palette_outputs.items():
            (GFX / f'stage1a_room{room}_pal.bin').write_bytes(palette_data)
            print(f'Updated room {room} palette using unreferenced CRAM slots')
        print('Copied room sprite blobs and generated game/src/stage1a_event_assets.h')
    for room in reports:
        compact = ', '.join(
            f"{obj['object_type']}->L{obj['md_palette_line']} "
            f"({obj['exact_color_percent']:.1f}% exact)"
            for obj in room['objects'])
        print(f"room {room['room']}: {room['sprite_tile_count']} sprite tiles; {compact}")
    print(f'Wrote {args.output / "report.json"}')


if __name__ == '__main__':
    main()
