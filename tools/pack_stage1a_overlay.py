#!/usr/bin/env python3
"""Pack the captured STG1A playfield and fixed HUD into the Mega Drive's four palettes.

The save-state CRAM was captured during a fade, so this packer uses the retail
STG1A palette from the extracted disc block. The playfield uses BAT rows 0-31;
the fixed HUD uses rows 50-53. Background and HUD colors share palette lines
0-2, leaving line 3 for the captured player sprites.
"""
import argparse
import json
import struct
from pathlib import Path

from pack_stage_state import ROOT, load
from pce2md import pce_color_to_md, pce_tile_to_md
from pce_gfx import bg_tile_pixels


DEFAULT_STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
DEFAULT_PALETTE = ROOT / 'build/stg_extract/STG1A_pal.bin'
DEFAULT_OUT = ROOT / 'game/res/gfx'
BG_ROW, BG_COLS, BG_ROWS = 0, 40, 32
HUD_ROW, HUD_COLS, HUD_ROWS = 50, 40, 4


def read_window(words, row, cols, rows):
    pairs = []
    for y in range(rows):
        for x in range(cols):
            entry = words[((row + y) & 63) * 64 + x]
            pairs.append((entry & 0x0fff, entry >> 12))
    return pairs


def assign_palettes(palette_colors):
    """Fit every source background palette exactly into MD lines 0-2."""
    palettes = sorted(palette_colors, key=lambda p: (-len(palette_colors[p]), p))
    assignment = {}
    bins = [{0}, {0}, {0}]

    def visit(index):
        if index == len(palettes):
            return True
        palette = palettes[index]
        candidates = sorted(range(3), key=lambda line: (
            len(bins[line] | palette_colors[palette]), line))
        for line in candidates:
            merged = bins[line] | palette_colors[palette]
            if len(merged) > 16:
                continue
            previous = bins[line]
            bins[line] = merged
            assignment[palette] = line
            if visit(index + 1):
                return True
            bins[line] = previous
            del assignment[palette]
        return False

    if not visit(0):
        sizes = {palette: len(colors) for palette, colors in palette_colors.items()}
        raise ValueError('STG1A background and HUD colors do not fit lines 0-2: %s' % sizes)
    return assignment, bins


def pack_pair(pair, line, vram, cram_words, color_slots):
    tile, palette = pair
    source = vram[tile * 32:tile * 32 + 32]
    converted = bytearray(pce_tile_to_md(source))
    slots = color_slots[line]
    for i, value in enumerate(converted):
        hi, lo = value >> 4, value & 15
        hi_color = 0 if hi == 0 else pce_color_to_md(cram_words[palette * 16 + hi])
        lo_color = 0 if lo == 0 else pce_color_to_md(cram_words[palette * 16 + lo])
        converted[i] = (slots[hi_color] << 4) | slots[lo_color]
    return converted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=DEFAULT_STATE)
    parser.add_argument('--palette', type=Path, default=DEFAULT_PALETTE)
    parser.add_argument('--out-dir', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    state = load(args.state)
    vram = state['VRAM']
    bat_words = struct.unpack('<4096H', vram[:0x2000])
    palette_data = args.palette.read_bytes()[0x64:0x64 + 512]
    if len(palette_data) != 512:
        parser.error('retail STG1A palette must contain 512 bytes at offset 0x64')
    cram_words = struct.unpack('<256H', palette_data)

    bg_pairs = read_window(bat_words, BG_ROW, BG_COLS, BG_ROWS)
    hud_pairs = read_window(bat_words, HUD_ROW, HUD_COLS, HUD_ROWS)
    all_pairs = list(dict.fromkeys(bg_pairs + hud_pairs))

    palette_colors = {}
    for tile, palette in all_pairs:
        src = tile * 32
        if src + 32 > len(vram):
            raise ValueError('BAT tile %d lies outside the captured VRAM' % tile)
        colors = palette_colors.setdefault(palette, {0})
        for row in bg_tile_pixels(vram[src:src + 32]):
            for pixel in row:
                if pixel:
                    colors.add(pce_color_to_md(cram_words[palette * 16 + pixel]))

    palette_map, line_colors = assign_palettes(palette_colors)
    color_slots = []
    md_palette = [0] * 64
    for line, colors in enumerate(line_colors):
        slots = {0: 0}
        ordered = sorted(colors - {0})
        for index, color in enumerate(ordered, 1):
            slots[color] = index
            md_palette[line * 16 + index] = color
        color_slots.append(slots)

    tile_index = {pair: index for index, pair in enumerate(all_pairs)}
    tiles = bytearray()
    for pair in all_pairs:
        tiles.extend(pack_pair(pair, palette_map[pair[1]], vram, cram_words,
                               color_slots))

    def make_map(pairs):
        result = bytearray()
        for tile, palette in pairs:
            entry = tile_index[(tile, palette)] | (palette_map[palette] << 13)
            result.extend(entry.to_bytes(2, 'big'))
        return result

    maps = make_map(bg_pairs)
    hud_maps = make_map(hud_pairs)
    md_palette_bytes = b''.join(word.to_bytes(2, 'big') for word in md_palette)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        'stage1a_state_tiles.bin': bytes(tiles),
        'stage1a_state_maps.bin': bytes(maps),
        'stage1a_state_hud_maps.bin': bytes(hud_maps),
        'stage1a_state_pal.bin': md_palette_bytes,
    }
    for name, data in outputs.items():
        (args.out_dir / name).write_bytes(data)

    metadata = {
        'source': str(args.state),
        'palette_source': str(args.palette) + ':0x64',
        'background': {'row': BG_ROW, 'columns': BG_COLS, 'rows': BG_ROWS,
                       'map_bytes': len(maps)},
        'hud': {'row': HUD_ROW, 'columns': HUD_COLS, 'rows': HUD_ROWS,
                'map_bytes': len(hud_maps)},
        'background_tiles': len(set(bg_pairs)),
        'hud_tiles': len(set(hud_pairs)),
        'shared_background_hud_tiles': len(set(bg_pairs) & set(hud_pairs)),
        'tiles': len(all_pairs),
        'tile_bytes': len(tiles),
        'palette_lines': {str(key): value for key, value in sorted(palette_map.items())},
        # Background/HUD share lines 0-2; the actor packer fills line 3 next.
        'line_color_counts': [len(colors) for colors in line_colors] + [16],
        'player_palette_line': 3,
        'free_player_entries': list(range(1, 16)),
    }
    (args.out_dir / 'stage1a_state.json').write_text(
        json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    header = ('#ifndef VALIS3_STAGE1A_STATE_ASSETS_H\n'
              '#define VALIS3_STAGE1A_STATE_ASSETS_H\n'
              '#define STAGE1A_STATE_TILE_COUNT %d\n'
              '#define STAGE1A_STATE_HUD_COLS %d\n'
              '#define STAGE1A_STATE_HUD_ROWS %d\n'
              '#endif\n' % (len(all_pairs), HUD_COLS, HUD_ROWS))
    (ROOT / 'game/src/stage1a_state_assets.h').write_text(header, encoding='ascii')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
