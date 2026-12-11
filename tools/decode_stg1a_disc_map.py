#!/usr/bin/env python3
"""Check the STG1A disc map candidate against the supplied PCE BAT.

The candidate begins at block offset $29F0 (a 32x24 word window). Logical
tile patterns begin at $6000 and map directly to PCE tile indices $100-$7FF.
The candidate is compared with every same-sized window in the save state's
BAT. A high exact match is evidence for a map; a heuristic hit alone is not.
"""
import json
from pathlib import Path
import struct

import numpy as np

from pack_stage_state import ROOT, STEM, load
from cd_data import read_mode1_user_sectors

TRACK = ROOT / 'build/extracted/data/track_02.bin'
STATE = ROOT / 'states' / (STEM + '.stg1a.mc1')
OUT = ROOT / 'build/stg1a-review-20261203/disc-map-correlation.json'
SECTOR = 304
BLOCK_SIZE = 0x14000
TILE_OFFSET = 0x6000
MAP_OFFSET = 0x29F0
MAP_COLS, MAP_ROWS = 32, 24


def block_tile_offset(tile):
    if not 0x100 <= tile < 0x800:
        return None
    return TILE_OFFSET + (tile - 0x100) * 32


def main():
    disc = TRACK.read_bytes()
    block = read_mode1_user_sectors(disc, SECTOR, 40)
    if len(block) != BLOCK_SIZE:
        raise ValueError('STG1A block is not exactly 40 user sectors')
    if block[:5] != b'STG1A':
        raise ValueError('track-2 sector 304 is not STG1A')
    state = load(STATE)
    vram = state['VRAM']
    bat = np.frombuffer(vram, dtype='<u2')[2048:4096].reshape(32, 64)

    block_to_vram = {}
    for index in range(0x100, 0x800):
        offset = block_tile_offset(index)
        if offset is None or offset + 32 > len(block):
            continue
        pattern = block[offset:offset + 32]
        if pattern == vram[index * 32:(index + 1) * 32]:
            block_to_vram[index] = index

    raw = np.frombuffer(block[MAP_OFFSET:MAP_OFFSET + MAP_COLS * MAP_ROWS * 2],
                        dtype='<u2')
    converted = np.full(raw.shape, 0xFFFF, dtype=np.uint16)
    for i, word in enumerate(raw):
        tile = int(word & 0x0FFF)
        if tile in block_to_vram:
            converted[i] = (word & 0xF000) | block_to_vram[tile]

    valid = converted != 0xFFFF
    best = (0, -1, -1)
    exact = []
    for y in range(MAP_ROWS + 1 - 24):
        for x in range(64 - MAP_COLS + 1):
            target = bat[y:y + MAP_ROWS, x:x + MAP_COLS].reshape(-1)
            count = int(np.count_nonzero((converted == target) & valid))
            if count > best[0]:
                best = (count, x, y)
            if count == int(valid.sum()):
                exact.append((x, y))

    report = {
        'source': str(TRACK.relative_to(ROOT)),
        'state': str(STATE.relative_to(ROOT)),
        'sector': SECTOR,
        'block_offset': hex(MAP_OFFSET),
        'tile_data_offset': hex(TILE_OFFSET),
        'tile_index_mapping': 'direct PCE index (tile $100 + source index)',
        'map_size': [MAP_COLS, MAP_ROWS],
        'mapped_tile_indices': len(block_to_vram),
        'mapped_map_cells': int(valid.sum()),
        'map_cells': int(raw.size),
        'best_exact_cell_count': best[0],
        'best_position_x_y': [best[1], best[2]],
        'exact_positions': exact,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
