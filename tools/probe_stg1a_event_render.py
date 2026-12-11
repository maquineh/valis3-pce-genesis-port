#!/usr/bin/env python3
"""Capture STG1A runtime sprites through the original PCE draw routine.

The probe runs the source room initializer, the first two full area-2 frames
or the other room's event handler, calls the per-object renderer at $5B96,
records its SAT entries, and renders decoded frames over both room maps.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from compare_stg1a_room_pack import BG_COLS, BG_ROW, BG_ROWS, verify_map
from extract_stg1a_event_objects import STATE, decode_frame
from pce_gfx import vce_word_to_rgb
from pce_state import decompress, parse
from probe_stg1a_event_objects import (
    EVENTS, ROOM_HANDLERS, ROOM_INITIALIZER, call, make_system,
)
from probe_stg1a_outer_loop import call_source_frame
from probe_stg1a_rooms import SYSCARD
from probe_stg1a_stream import initialize_room, write_work
from render_pce_state import render_background

GFX = ROOT / 'game/res/gfx'
DEFAULT_ADAPTATION = ROOT / 'build/stg1a-review-20261203/event-objects/md-adaptation/report.json'
SAT_BUFFER_PAGE = 0x3A
PCE_SCREEN_X_BIAS = 32
PCE_SCREEN_Y_BIAS = 64
PCE_DRAW_Y_BIAS = 56


def event_index(emu, slot):
    return 16 + slot


def get_raw_coordinates(emu, index):
    # $2569/$2582 hold X; $2537/$2550 hold Y.
    x = (emu.read(0x2582 + index) << 8) | emu.read(0x2569 + index)
    y = (emu.read(0x2550 + index) << 8) | emu.read(0x2537 + index)
    return x, y


def direct_draw(emu, index):
    # $5B96 consumes the object's selected animation frame and appends the
    # exact 8-byte PCE SAT records through $D4BE. Give it a safe work-RAM page.
    emu.mem[0x1F0000 + 0x2D] = 0
    emu.mem[0x1F0000 + 0x2E] = SAT_BUFFER_PAGE
    emu.write(0x309A, 64)
    emu.cpu.x = index
    steps = call(emu, 0x5B96)
    cursor = emu.mem[0x1F0000 + 0x2D]
    page = emu.mem[0x1F0000 + 0x2E]
    byte_count = (page - SAT_BUFFER_PAGE) * 256 + cursor
    if byte_count % 8:
        raise RuntimeError(f'object {index}: renderer emitted {byte_count} non-SAT bytes')
    raw = bytes(emu.read(0x3A00 + offset) for offset in range(byte_count))
    entries = []
    for offset in range(0, byte_count, 8):
        y, x, pattern, attr = struct.unpack_from('<4H', raw, offset)
        entries.append({'sat_y': y, 'sat_x': x, 'pattern': pattern,
                        'attr': attr,
                        'screen_x': (x & 0x03FF) - PCE_SCREEN_X_BIAS,
                        'screen_y': (y & 0x03FF) - PCE_SCREEN_Y_BIAS})
    return steps, entries


def source_wrapper_sat(emu):
    """Snapshot the SAT produced by the last complete $42D8 frame."""
    page = emu.read(0x202E)
    cursor = emu.read(0x202D)
    byte_count = max(0, (page - 0x3E) * 256 + cursor)
    byte_count = min(byte_count, 64 * 8)
    entries = []
    for offset in range(0, byte_count - byte_count % 8, 8):
        y, x, pattern, attr = struct.unpack(
            '<4H', bytes(emu.read(0x3E00 + offset + i) for i in range(8)))
        entries.append({
            'index': offset // 8,
            'screen_x': (x & 0x03FF) - PCE_SCREEN_X_BIAS,
            'screen_y': (y & 0x03FF) - PCE_SCREEN_Y_BIAS,
            'pattern': pattern,
            'attr': attr,
        })
    return {
        'sat_page': page,
        'sat_cursor': cursor,
        'entry_count': len(entries),
        'entries': entries,
    }


def md_rgb(word):
    return tuple(((word >> shift) & 7) * 255 // 7 for shift in (1, 5, 9))


def remap_image(indexed, mapping, palette, line):
    image = Image.new('RGBA', (len(indexed[0]), len(indexed)), (0, 0, 0, 0))
    pixels = image.load()
    for y, row in enumerate(indexed):
        for x, value in enumerate(row):
            if value:
                pixels[x, y] = (*md_rgb(palette[line * 16 + mapping[value]]), 255)
    return image


def remap_chunk_image(indexed, chunks, palette, horizontal_flip=False):
    width, height = len(indexed[0]), len(indexed)
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    pixels = image.load()
    for chunk in chunks:
        left = (width - chunk['x'] - chunk['width']
                if horizontal_flip else chunk['x'])
        mapping = chunk['source_index_to_md_slot']
        line = chunk['palette']
        for y in range(chunk['height']):
            for x in range(chunk['width']):
                value = indexed[chunk['y'] + y][left + x]
                if value:
                    pixels[left + x, chunk['y'] + y] = (
                        *md_rgb(palette[line * 16 + mapping[value]]), 255)
    return image


def render_room(state, syscard, adaptation, room, output_dir,
                room1_source_updates):
    emu = make_system(state, syscard)
    init_steps = initialize_room(emu, room)
    if room == 1:
        # Type 16 and the later Type 17 animation change are created by the
        # resident game loop, not by the room's static event handler. The
        # frame helper runs the PCE $D4B0 SAT initializer before each update.
        handler_steps = 0
        for _ in range(room1_source_updates):
            emu.cpu.zp_write(0x22, 0)
            emu.cpu.zp_write(0x23, 0)
            write_work(emu, 0x3039, 0)
            write_work(emu, 0x303A, 0)
            returned, steps, _waits = call_source_frame(emu, 0x42D8)
            if not returned:
                raise RuntimeError('STG1A area-2 source frame did not return')
            handler_steps += steps
        handler_label = (f'$42D8, {room1_source_updates} source updates')
        wrapper_sat = source_wrapper_sat(emu)
        render_events = [
            {'type': 16, 'slot': 6,
             'source': 'full outer loop $42D8, update 2'},
            *EVENTS[room],
        ]
    else:
        handler = ROOM_HANDLERS[room]
        handler_steps = call(emu, handler)
        handler_label = f'${handler:04X}'
        wrapper_sat = None
        render_events = EVENTS[room]
    cdram = state['CDRAM'][2]
    vram = bytes(emu.vram)
    bg_words = struct.unpack('<256H', cdram[0xA264:0xA264 + 512])
    pce_colors = [vce_word_to_rgb(value) for value in bg_words]
    pce_background, _ = render_background(vram, pce_colors,
                                          emu.regs[7], emu.regs[8])

    md_tiles = (GFX / 'stage1a_state_tiles.bin').read_bytes()
    md_map = (GFX / f'stage1a_room{room}_map.bin').read_bytes()
    palette_data = (GFX / f'stage1a_room{room}_pal.bin').read_bytes()
    if len(palette_data) != 130 or palette_data[:2] != bytes((0, 63)):
        raise ValueError(f'room {room}: malformed 64-entry Mega Drive palette')
    md_palette = struct.unpack('>64H', palette_data[2:])
    pce_bat = struct.unpack('<4096H', vram[:0x2000])
    md_background, bg_pixels, bg_mismatches = verify_map(
        vram, pce_bat, md_tiles, md_map, md_palette, bg_words,
        BG_COLS, BG_ROWS, BG_ROW)
    md_background = md_background.crop((0, 0, 320, 240))

    report_room = next(item for item in adaptation['rooms']
                       if item['room'] == room)
    object_reports = {item['object_type']: item
                      for item in report_room['objects']}
    pce_scene = pce_background.copy()
    md_scene = md_background.copy()
    objects = []

    for event in render_events:
        index = event_index(emu, event['slot'])
        object_type = event['type']
        frame = emu.read(0x246F + index)
        class_flags = emu.read(0x23F2 + index)
        horizontal_flip = bool(class_flags & 0x80)
        pce_palette_id = cdram[0xA09C + object_type * 19 + 3]
        source_image, indexed, descriptor, parts, origin = decode_frame(
            cdram, vram, frame, pce_palette_id)
        draw_steps, sat_entries = direct_draw(emu, index)
        x_raw, y_raw = get_raw_coordinates(emu, index)
        camera_x = emu.read(0x29E6) | (emu.read(0x29E7) << 8)
        camera_y = emu.read(0x29E8) | (emu.read(0x29E9) << 8)
        coordinate_anchor = [
            (x_raw - camera_x) / 16,
            (y_raw - camera_y) / 16 +
            (PCE_DRAW_Y_BIAS - PCE_SCREEN_Y_BIAS),
        ]
        sat_anchor_candidates = []
        for part, sat in zip(parts, sat_entries):
            expected_x = (-part['x'] - part['width']
                          if horizontal_flip else part['x'])
            sat_anchor_candidates.append((
                sat['screen_x'] - expected_x,
                sat['screen_y'] - part['y'],
            ))
        sat_anchor_consistent = (
            len(parts) == len(sat_entries) and bool(sat_anchor_candidates) and
            len({candidate[0] for candidate in sat_anchor_candidates}) == 1 and
            len({candidate[1] for candidate in sat_anchor_candidates}) == 1
        )
        if sat_anchor_consistent:
            anchor_x, anchor_y = sat_anchor_candidates[0]
        else:
            anchor_x, anchor_y = coordinate_anchor

        if horizontal_flip:
            source_image = source_image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            indexed = [row[::-1] for row in indexed]
            origin = [-origin[0] - source_image.width, origin[1]]

        object_report = object_reports[object_type]
        frame_report = next(item for item in object_report['frames']
                            if item['id'] == frame)
        mapping = object_report['source_index_to_md_slot']
        line = object_report['md_palette_line']
        if frame_report['chunks'] and (
                'source_index_to_md_slot' in frame_report['chunks'][0]):
            target_image = remap_chunk_image(
                indexed, frame_report['chunks'], md_palette,
                horizontal_flip)
        else:
            target_image = remap_image(indexed, mapping, md_palette, line)
        left = round(anchor_x + origin[0])
        top = round(anchor_y + origin[1])
        pce_scene.paste(source_image, (left, top), source_image)
        md_scene.paste(target_image, (left, top), target_image)

        layout_rows = []
        for part, sat in zip(parts, sat_entries):
            expected_x_offset = (-part['x'] - part['width']
                                 if horizontal_flip else part['x'])
            expected_y_offset = part['y']
            actual_x_offset = sat['screen_x'] - anchor_x
            actual_y_offset = sat['screen_y'] - anchor_y
            flags = (sat['attr'] >> 8) & 0xFF
            expected_flags = part['flags'] ^ (0x08 if horizontal_flip else 0)
            layout_rows.append({
                'descriptor': part,
                'sat': sat,
                'expected_screen_offset': [expected_x_offset, expected_y_offset],
                'observed_screen_offset': [actual_x_offset, actual_y_offset],
                'expected_sprite_flags': expected_flags,
                'observed_sprite_flags': flags,
                'matches': (sat['pattern'] == part['pattern'] and
                            actual_x_offset == expected_x_offset and
                            actual_y_offset == expected_y_offset and
                            flags == expected_flags),
            })
        if len(parts) != len(sat_entries):
            layout_ok = False
        else:
            layout_ok = all(row['matches'] for row in layout_rows)
        wrapper_matches = None
        if wrapper_sat is not None:
            wrapper_components = {
                (item['pattern'], item['screen_x'], item['screen_y'])
                for item in wrapper_sat['entries']
            }
            wrapper_matches = sum(
                (item['pattern'], item['screen_x'], item['screen_y'])
                in wrapper_components for item in sat_entries)
        objects.append({
            'object_type': object_type,
            'event': event,
            'object_array_index': index,
            'frame': frame,
            'animation_id': emu.read(0x243D + index),
            'class_flags': class_flags,
            'source_horizontal_flip': horizontal_flip,
            'world_x_12_4_raw': x_raw,
            'world_x_pixels': x_raw / 16,
            'world_y_12_4_raw': y_raw,
            'world_y_pixels': y_raw / 16,
            'camera_x_12_4_raw': camera_x,
            'camera_y_12_4_raw': camera_y,
            'coordinate_anchor_screen_pixels': coordinate_anchor,
            'sat_derived_draw_anchor_screen_pixels': (
                [anchor_x, anchor_y] if sat_anchor_consistent else None),
            'sat_anchor_consistent': sat_anchor_consistent,
            'anchor_screen_pixels': [anchor_x, anchor_y],
            'source_draw': '$5B96 -> $7952/$796C -> $D4BE',
            'source_draw_context': (
                'manual per-object call after room execution; compare with '
                'source_wrapper_sat to determine whether the full frame emitted it'),
            'draw_cpu_steps': draw_steps,
            'sat_component_count': len(sat_entries),
            'descriptor_sat_layout_exact': layout_ok,
            'full_loop_sat_component_matches': wrapper_matches,
            'full_loop_sat_components_available': (
                len(sat_entries) if wrapper_sat is not None else None),
            'components': layout_rows,
            'md_palette_line': line,
            'md_palette_mapping': mapping,
            'frame_dimensions': frame_report['dimensions'],
            'frame_origin_from_anchor': origin,
            'target_draw_top_left': [left, top],
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    pce_path = output_dir / f'room{room}_pce_vs_md_scene.png'
    panel = Image.new('RGB', (256 + 24 + 320, 264), (24, 26, 31))
    draw = ImageDraw.Draw(panel)
    draw.text((8, 4), 'PCE 256x224 - source event renderer',
              fill=(235, 235, 235))
    draw.text((288, 4), 'Mega Drive 320x240 - adapted assets',
              fill=(235, 235, 235))
    panel.paste(pce_scene, (0, 24))
    panel.paste(md_scene, (280, 24))
    panel.save(pce_path)
    return {
        'room': room,
        'room_initializer': f'${ROOM_INITIALIZER:04X}',
        'room_initializer_cpu_steps': init_steps,
        'source_execution': handler_label,
        'source_execution_cpu_steps': handler_steps,
        'source_updates': room1_source_updates if room == 1 else 0,
        'source_wrapper_sat': wrapper_sat,
        'source_vdc_scroll': [emu.regs[7], emu.regs[8]],
        'source_viewport': [256, 224],
        'target_viewport': [320, 240],
        'background_pixels_compared': bg_pixels,
        'background_color_mismatches': bg_mismatches,
        'scene_comparison': pce_path.name,
        'objects': objects,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--syscard', type=Path, default=SYSCARD)
    parser.add_argument('--adaptation-report', type=Path,
                        default=DEFAULT_ADAPTATION)
    parser.add_argument('--output-dir', type=Path,
                        default=ROOT / 'build/stg1a-review-20261203/event-objects/runtime-scenes')
    parser.add_argument('--room1-source-updates', type=int, default=2,
                        help='run this many complete $42D8 source updates before rendering room 1')
    args = parser.parse_args()
    if args.room1_source_updates < 1:
        parser.error('--room1-source-updates must be positive')
    state = parse(decompress(str(args.state)))
    syscard = args.syscard.read_bytes()
    adaptation = json.loads(args.adaptation_report.read_text(encoding='utf-8'))
    if state['CDRAM'][2][0xA000:0xA005] != b'STG1A':
        raise ValueError('expected an STG1A state')
    rooms = [render_room(state, syscard, adaptation, room, args.output_dir,
                         args.room1_source_updates)
             for room in sorted(EVENTS)]
    report = {
        'state': str(args.state),
        'coordinate_system': {
            'format': '12.4 fixed-point pixels',
            'x_arrays': ['$2569', '$2582'],
            'y_arrays': ['$2537', '$2550'],
            'camera_x': ['$29E6', '$29E7'],
            'camera_y': ['$29E8', '$29E9'],
            'pce_sprite_anchor_bias': {'x_pixels': 0, 'y_pixels': -8},
            'hardware_sat_to_screen_bias': {'x_pixels': -32, 'y_pixels': -64},
        },
        'render_method': 'source room initializer and event handler; for area 2, the complete $42D8 frame SAT is recorded before manual per-object $5B96 calls; frame descriptor, camera transform and SAT writer run from the PCE code',
        'target_method': 'the room map is rendered from the exact Mega Drive tiles/map/CRAM resources; event colors use the room palette mapping in the adaptation report',
        'limitations': [
            'Area 2 event objects are captured after the requested number of complete source updates; other scripted objects are captured after their room event handlers. This is a render comparison, not a synchronized gameplay replay.',
            'The full-loop SAT runs after the retail $D4B0 initializer; manual $5B96 calls remain separate and are compared against the wrapper components.',
            'The Mega Drive panel is an asset render at 320x240, not an emulator capture; EU/PAL BIOS is unavailable locally.',
            'Type 16 is identified only by its runtime type/state/animation fields; its name, collision, damage and AI response remain unverified.',
        ],
        'rooms': rooms,
    }
    path = args.output_dir / 'report.json'
    path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for room in rooms:
        print(f"room {room['room']}: {len(room['objects'])} objects; "
              f"SAT layouts exact={all(o['descriptor_sat_layout_exact'] for o in room['objects'])}; "
              f"background mismatches={room['background_color_mismatches']}")
    print(f'Wrote {path}')


if __name__ == '__main__':
    main()
