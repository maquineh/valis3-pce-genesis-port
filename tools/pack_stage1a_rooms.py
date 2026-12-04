#!/usr/bin/env python3
"""Pack the four runtime STG1A BAT rooms for the Mega Drive VDP.

Each room gets its own 40x32 playfield map, 40x4 fixed HUD map, and 64-color
CRAM image. Background/HUD colors are assigned to MD palette lines 0-2;
palette line 3 is copied from the existing player-actor palette.
"""
import json
import struct
from collections import Counter
from pathlib import Path

from pack_stage1a_overlay import assign_palettes, read_window
from pack_stage_state import ROOT, load
from pce2md import pce_color_to_md, pce_tile_to_md
from pce_gfx import bg_tile_pixels


ROOM_DIR = ROOT / 'build/stg1a-review-20261203/runtime-rooms'
STREAM_MAPS = {
    0: ROOT / 'build/stg1a-review-20261203/live-stream/room0-full-sweep/streamed-map-cells.json',
    2: ROOT / 'build/stg1a-review-20261203/live-stream/room2-full-sweep-vram/streamed-map-cells.json',
    3: ROOT / 'build/stg1a-review-20261203/live-stream/room3-full-sweep-vram/streamed-map-cells.json',
}
STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
PALETTE = ROOT / 'build/stg_extract/STG1A_pal.bin'
OUT = ROOT / 'game/res/gfx'
BG_ROW, BG_COLS, BG_ROWS, HUD_COLS, HUD_ROWS = 7, 40, 32, 40, 4


def assign_tile_palette_lines(tile_colors):
    """Place each PCE tile's colors in one of the three background CRAM lines.

    A long PCE room can use more source palette IDs than the initial view.
    Assigning each tile independently lets unrelated tiles share a Genesis
    line while keeping the player's fourth line intact.
    """
    unique_sets = sorted({frozenset(colors) for colors in tile_colors.values()},
                         key=lambda colors: (-len(colors), tuple(sorted(colors))))
    bins = [{0}, {0}, {0}]
    failed = set()
    node_count = 0

    def visit(index, current):
        nonlocal node_count
        node_count += 1
        if node_count > 500_000:
            return None
        if index == len(unique_sets):
            return current
        canonical = tuple(sorted(tuple(sorted(line)) for line in current))
        key = (index, canonical)
        if key in failed:
            return None

        colors = unique_sets[index]
        if any(colors <= line for line in current):
            result = visit(index + 1, current)
            if result is not None:
                return result
            failed.add(key)
            return None

        seen_lines = set()
        candidates = sorted(range(3), key=lambda line: (
            len(current[line] | colors), line))
        for line in candidates:
            signature = frozenset(current[line])
            if signature in seen_lines:
                continue
            seen_lines.add(signature)
            merged = current[line] | colors
            if len(merged) > 16:
                continue
            updated = [set(values) for values in current]
            updated[line] = merged
            result = visit(index + 1, updated)
            if result is not None:
                return result
        failed.add(key)
        return None

    result = visit(0, bins)
    if result is None:
        raise ValueError('room0 streamed tile colors do not fit three exact background palette lines')
    line_for_colors = {frozenset(colors): line
                       for line, palette in enumerate(result)
                       for colors in unique_sets if colors <= palette}
    assignments = {key: line_for_colors[frozenset(colors)]
                   for key, colors in tile_colors.items()}
    return assignments, result, node_count


def pack_pattern(pattern, palette, line, cram_words, color_slots):
    converted = bytearray(pce_tile_to_md(pattern))
    slots = color_slots[line]
    for index, value in enumerate(converted):
        high, low = value >> 4, value & 15
        high_color = (0 if high == 0 else
                      pce_color_to_md(cram_words[palette * 16 + high]))
        low_color = (0 if low == 0 else
                     pce_color_to_md(cram_words[palette * 16 + low]))
        converted[index] = (slots[high_color] << 4) | slots[low_color]
    return converted


def main():
    state = load(STATE)
    base_vram = state['VRAM']
    base_words = struct.unpack('<4096H', base_vram[:0x2000])
    hud_pairs = read_window(base_words, 50, HUD_COLS, HUD_ROWS)
    palette_data = PALETTE.read_bytes()[0x64:0x64 + 512]
    if len(palette_data) != 512:
        raise ValueError('retail STG1A palette must contain 512 bytes at offset 0x64')
    cram_words = struct.unpack('<256H', palette_data)
    actor_palette = struct.unpack('>64H',
                                  (OUT / 'stage1a_state_actor_pal.bin').read_bytes())
    cdram = state['CDRAM']
    if cdram[0xA000:0xA005] != b'STG1A' or cdram[0xA011] != 4:
        raise ValueError('save state does not contain the expected four-room STG1A block')
    descriptors = [list(cdram[0xA014 + room * 8:0xA014 + (room + 1) * 8])
                   for room in range(4)]

    stream_data = {}
    for stream_room, stream_map in STREAM_MAPS.items():
        if not stream_map.is_file():
            continue
        source_map = json.loads(stream_map.read_text(encoding='utf-8'))
        if source_map.get('room') != stream_room:
            raise ValueError(f'room{stream_room} stream map has the wrong source room ID')
        cells = {(cell['x'], cell['y']): cell for cell in source_map['cells']}
        if not cells:
            continue
        columns = max(x for x, _ in cells) + 1
        rows = max(y for _, y in cells) + 1
        summary_path = stream_map.parent / 'summary.json'
        snapshot_dir = stream_map.parent / 'vram-snapshots'
        if (len(cells) != columns * rows or min(cells) != (0, 0) or
                not snapshot_dir.is_dir() or not summary_path.is_file()):
            raise ValueError(f'room{stream_room} stream map lacks a complete capture')
        summary = json.loads(summary_path.read_text(encoding='utf-8'))
        camera_span_pixels = abs(
            summary['camera_final_12_4'][0] -
            summary['camera_initial_12_4'][0]) // 16
        camera_axis = summary.get('sweep_axis')
        if camera_axis == 'x':
            visible_columns = min(columns, camera_span_pixels // 8 + 32)
            visible_rows = min(rows, 28)
        elif camera_axis == 'y':
            visible_columns = min(columns, 32)
            visible_rows = min(rows, camera_span_pixels // 8 + 28)
        else:
            raise ValueError(f'room{stream_room} stream needs an X or Y camera sweep')
        snapshots = {}
        for snapshot in snapshot_dir.glob('frame_*.bin'):
            frame = int(snapshot.stem[-4:])
            snapshots[frame] = snapshot.read_bytes()
        if not snapshots:
            raise ValueError(f'room{stream_room} stream map has no source VRAM snapshots')

        grid = [[None] * columns for _ in range(rows)]
        for y in range(rows):
            for x in range(columns):
                cell = cells[(x, y)]
                visible = cell.get('pce_source_window')
                inside_pce_view = x < visible_columns and y < visible_rows
                if inside_pce_view and not visible:
                    raise ValueError(
                        f'room{stream_room} cell ({x},{y}) never entered the PCE 256-pixel view')
                if inside_pce_view:
                    source_word = visible['word']
                    source_frame = visible['frame']
                else:
                    source_word = cell['entries'][-1]['word']
                    source_frame = max(snapshots)
                source_vram = snapshots[source_frame]
                tile, pal = source_word & 0x0FFF, source_word >> 12
                pattern = bytes(source_vram[tile * 32:tile * 32 + 32])
                if len(pattern) != 32:
                    raise ValueError(f'room{stream_room} BAT tile {tile} is outside captured VRAM')
                grid[y][x] = (tile, pal, pattern)
        stream_data[stream_room] = {
            'path': stream_map, 'columns': columns, 'rows': rows,
            'visible_columns': visible_columns, 'visible_rows': visible_rows,
            'grid': grid,
            'snapshots': snapshots,
        }

    all_tiles = bytearray()
    metadata = {'source': str(ROOM_DIR), 'rooms': [], 'tile_count': 0,
                'actor_palette_source': 'stage1a_state_actor_pal.bin[48:64]',
                'playfield_bat_crop': {'row': BG_ROW, 'column': 0,
                                       'columns': BG_COLS, 'rows': BG_ROWS,
                                       'source_vdc_scroll_y': 56},
                'room_descriptors': [{'bytes': d, 'spawn_x': d[4], 'spawn_y': d[5],
                                      'exit_x': d[6], 'exit_y': d[7],
                                      'exit_axis': 'y' if d[7] else 'x'}
                                     for d in descriptors]}
    for stream_room, stream in stream_data.items():
        metadata[f'room{stream_room}_stream_map'] = {
            'source': str(stream['path']), 'columns': stream['columns'],
            'rows': stream['rows'],
            'bytes': stream['columns'] * stream['rows'] * 2,
            'pce_visible_columns': stream['visible_columns'],
            'pce_visible_rows': stream['visible_rows'],
            'encoding': 'column-major 16-bit Mega Drive plane entries',
            'source_capture': 'PCE room initializer plus 16-pixel camera steps',
            'pattern_capture': 'last source VRAM snapshot while the cell was in the PCE 256-pixel view; final BAT for the remaining lookahead columns',
        }
    for room in range(4):
        vram = (ROOM_DIR / f'room{room}.vram.bin').read_bytes()
        if len(vram) != 0x10000:
            raise ValueError(f'room{room}: expected 64 KiB VRAM snapshot')
        words = struct.unpack('<4096H', vram[:0x2000])
        bg_pairs = read_window(words, BG_ROW, BG_COLS, BG_ROWS)
        bg_keys = [(tile, pal, bytes(vram[tile * 32:tile * 32 + 32]))
                   for tile, pal in bg_pairs]
        stream = stream_data.get(room)
        room_stream_keys = []
        if stream:
            room_stream_keys = [stream['grid'][y][x]
                                for y in range(stream['rows'])
                                for x in range(stream['columns'])]
        hud_keys = [(tile, pal, bytes(vram[tile * 32:tile * 32 + 32]))
                    for tile, pal in hud_pairs]
        room_background_keys = list(dict.fromkeys(bg_keys + room_stream_keys))
        pairs = list(dict.fromkeys(room_background_keys + hud_keys))

        tile_colors = {}
        palette_colors = {}
        for key in pairs:
            tile, pal, pattern = key
            colors = {0}
            for row in bg_tile_pixels(pattern):
                for pixel in row:
                    if pixel:
                        colors.add(pce_color_to_md(cram_words[pal * 16 + pixel]))
            tile_colors[key] = colors
            palette_colors.setdefault(pal, {0}).update(colors)

        if stream:
            tile_lines, line_colors, palette_search_nodes = assign_tile_palette_lines(tile_colors)
            assignment_metadata = {
                'strategy': 'exact per-tile allocation to background lines 0-2',
                'source_palette_ids': sorted(palette_colors),
                'search_nodes': palette_search_nodes,
            }
        else:
            assignment, line_colors = assign_palettes(palette_colors)
            tile_lines = {key: assignment[key[1]] for key in pairs}
            assignment_metadata = {str(k): v for k, v in sorted(assignment.items())}
        color_slots = []
        md_palette = [0] * 64
        for line, colors in enumerate(line_colors):
            slots = {0: 0}
            for slot, color in enumerate(sorted(colors - {0}), 1):
                slots[color] = slot
                md_palette[line * 16 + slot] = color
            color_slots.append(slots)
        md_palette[48:64] = actor_palette[48:64]

        base_index = len(all_tiles) // 32
        tile_index = {pair: base_index + i for i, pair in enumerate(pairs)}
        for tile, pal, pattern in pairs:
            all_tiles.extend(pack_pattern(pattern, pal, tile_lines[(tile, pal, pattern)],
                                          cram_words, color_slots))

        def make_map(items):
            data = bytearray()
            for key in items:
                index = tile_index[key]
                entry = index | (tile_lines[key] << 13)
                data.extend(entry.to_bytes(2, 'big'))
            return bytes(data)

        def make_stream_map(stream_grid, columns, rows):
            data = bytearray()
            for x in range(columns):
                for y in range(rows):
                    key = stream_grid[y][x]
                    index = tile_index[key]
                    entry = index | (tile_lines[key] << 13)
                    data.extend(entry.to_bytes(2, 'big'))
            return bytes(data)

        (OUT / f'stage1a_room{room}_map.bin').write_bytes(make_map(bg_keys))
        (OUT / f'stage1a_room{room}_hud.bin').write_bytes(make_map(hud_keys))
        if stream:
            (OUT / f'stage1a_room{room}_stream_map.bin').write_bytes(
                make_stream_map(stream['grid'], stream['columns'], stream['rows']))
        (OUT / f'stage1a_room{room}_pal.bin').write_bytes(
            bytes((0, 63)) + struct.pack('>64H', *md_palette))
        metadata['rooms'].append({
            'room': room,
            'tile_base': base_index,
            'tile_count': len(pairs),
            'background_map_bytes': len(bg_pairs) * 2,
            'hud_map_bytes': len(hud_pairs) * 2,
            'stream_map_bytes': (stream['columns'] * stream['rows'] * 2
                                 if stream else 0),
            'palette_lines': assignment_metadata,
            'background_color_counts': [len(c) for c in line_colors],
            'background_palette_lines': [0, 1, 2],
            'player_palette_line': 3,
            'bat_palette_counts': {str(k): v for k, v in sorted(
                Counter(key[1] for key in room_background_keys).items())},
        })

    total_tiles = len(all_tiles) // 32
    if total_tiles + 4 * 48 + 1 > 2048:
        raise ValueError(f'room/player atlas exceeds 2048 VDP tiles: {total_tiles}')
    if total_tiles > 0x7ff:
        raise ValueError(f'room atlas exceeds the 11-bit Mega Drive tile index: {total_tiles}')
    (OUT / 'stage1a_state_tiles.bin').write_bytes(all_tiles)
    metadata['tile_count'] = total_tiles
    metadata['tile_bytes'] = len(all_tiles)
    metadata['player_tiles'] = 4 * 48
    metadata['vdp_tiles_used_with_blank'] = total_tiles + 4 * 48 + 1
    (OUT / 'stage1a_state.json').write_text(json.dumps(metadata, indent=2) + '\n',
                                            encoding='utf-8')
    (ROOT / 'game/src/stage1a_state_assets.h').write_text(
        '#ifndef VALIS3_STAGE1A_STATE_ASSETS_H\n'
        '#define VALIS3_STAGE1A_STATE_ASSETS_H\n'
        f'#define STAGE1A_STATE_TILE_COUNT {total_tiles}\n'
        f'#define STAGE1A_STATE_HUD_COLS {HUD_COLS}\n'
        f'#define STAGE1A_STATE_HUD_ROWS {HUD_ROWS}\n'
        '#define STAGE1A_ROOM_COUNT 4\n'
        '#define STAGE1A_ROOM_COLS 40\n'
        '#define STAGE1A_ROOM_ROWS 32\n'
        f'#define STAGE1A_ROOM0_STREAM_COLS {stream_data.get(0, {}).get("columns", 0)}\n'
        f'#define STAGE1A_ROOM0_STREAM_ROWS {stream_data.get(0, {}).get("rows", 0)}\n'
        f'#define STAGE1A_ROOM2_STREAM_COLS {stream_data.get(2, {}).get("columns", 0)}\n'
        f'#define STAGE1A_ROOM2_STREAM_ROWS {stream_data.get(2, {}).get("rows", 0)}\n'
        f'#define STAGE1A_ROOM3_STREAM_COLS {stream_data.get(3, {}).get("columns", 0)}\n'
        f'#define STAGE1A_ROOM3_STREAM_ROWS {stream_data.get(3, {}).get("rows", 0)}\n'
        'static const u8 stage1a_room_spawn_x[STAGE1A_ROOM_COUNT] = {'
        + ', '.join(f'0x{d[4]:02X}' for d in descriptors) + '};\n'
        'static const u8 stage1a_room_spawn_y[STAGE1A_ROOM_COUNT] = {'
        + ', '.join(f'0x{d[5]:02X}' for d in descriptors) + '};\n'
        'static const u8 stage1a_room_exit_x[STAGE1A_ROOM_COUNT] = {'
        + ', '.join(f'0x{d[6]:02X}' for d in descriptors) + '};\n'
        'static const u8 stage1a_room_exit_y[STAGE1A_ROOM_COUNT] = {'
        + ', '.join(f'0x{d[7]:02X}' for d in descriptors) + '};\n'
        '#endif\n', encoding='ascii')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
