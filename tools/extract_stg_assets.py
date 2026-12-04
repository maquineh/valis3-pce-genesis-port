"""Extract the ten STG stage blocks from the retail disc.

Verified layout (from the real Stage 2 save state and STG2A):
    +0x000  header ('STG1A'..'STG5A')
    +0x200  palette / colour tables (the live CRAM words appear from $264)
    +0x800  high-entropy region (runtime role not identified)
    +0xC00  Shift-JIS stage text
    +0x1000 variable stage data (record-like fields and, in some blocks, text)
    +0x6000 raw 4bpp tile graphics (tile index 0x100 upward, 32 bytes/tile)
Every block is exactly 40 user sectors (81920 bytes).

Outputs (build/stg_extract/):
    <name>_header.bin, <name>_pal.bin, <name>_text.bin,
    <name>_objects.bin (raw, not decoded), <name>_tiles.bin, manifest.json

Raw tiles of STG1A and STG2A are checked against the live VRAM dumps from
their Mednafen save states. The first 1024 patterns map directly to PCE tile
indices $100-$4FF in both. The gameplay BAT has not been matched
to the +0x800 or +0x1000 data; the stage-chunk decoder found so far writes
tile bytes. The `_objects.bin` output is a raw slice, not a decoded record
table; the source region varies between stages and can contain text.
"""
import json
import os
import sys

sys.path.insert(0, 'tools')

from pce_state import decompress, parse as parse_state
from cd_data import read_mode1_user_sectors

TRACK = 'build/extracted/data/track_02.bin'
STATE = 'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.mc0'
STATE_STG1A = 'states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1'
OUT = 'build/stg_extract'

BLOCKS = [
    (304, 'STG1A'), (344, 'STG2A'), (384, 'STG2B'), (424, 'STG2C'),
    (464, 'STG3A'), (504, 'STG3B'), (544, 'STG4A'), (584, 'STG4B'),
    (624, 'STG4C'), (664, 'STG5A'),
]

HEADER = 0x200
PAL = 0x200
TEXT = 0xC00
OBJECTS = 0x1000
TILES = 0x6000
BLOCK = 0x14000


def main():
    os.makedirs(OUT, exist_ok=True)
    disc = open(TRACK, 'rb').read()
    manifest = {'source': TRACK, 'block_bytes': BLOCK,
                'sector_reader': 'MODE1/2352 payloads (2048 B per sector)',
                'tile_base': 0x100,
                'tile_offset': TILES, 'stages': []}

    # Live Stage 1A and Stage 2A VRAM for direct tile-index verification.
    vrams = {}
    for name, path in (('STG1A', STATE_STG1A), ('STG2A', STATE)):
        if os.path.exists(path):
            v = parse_state(decompress(path))
            if 'VRAM' in v:
                vrams[name] = v['VRAM'][2]

    for sector, name in BLOCKS:
        blk = read_mode1_user_sectors(disc, sector, 40)
        assert len(blk) == BLOCK
        assert blk[:5] == name.encode(), (name, blk[:5])
        open(os.path.join(OUT, '%s_header.bin' % name), 'wb').write(blk[:HEADER])
        open(os.path.join(OUT, '%s_pal.bin' % name), 'wb').write(blk[PAL:PAL + 0x400])
        open(os.path.join(OUT, '%s_text.bin' % name), 'wb').write(blk[TEXT:TEXT + 0x400])
        open(os.path.join(OUT, '%s_objects.bin' % name), 'wb').write(blk[OBJECTS:TILES])
        tiles = blk[TILES:BLOCK]
        open(os.path.join(OUT, '%s_tiles.bin' % name), 'wb').write(tiles)
        count = len(tiles) // 32

        matched = None
        first_1024 = None
        vram = vrams.get(name)
        if vram is not None:
            matched = 0
            first_1024 = 0
            for t in range(count):
                tile = tiles[t * 32:(t + 1) * 32]
                is_match = vram[(0x100 + t) * 32:(0x101 + t) * 32] == tile
                matched += is_match
                if t < 1024:
                    first_1024 += is_match

        manifest['stages'].append({
            'name': name, 'sector': sector, 'tiles': count,
            'tile_bytes': len(tiles), 'vram_matched_tiles': matched,
            'vram_exact_first_1024': first_1024,
        })
        print('%s sector %3d: %4d tiles  vram_match=%s first_1024=%s' %
              (name, sector, count, matched, first_1024))

    json.dump(manifest, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=2)
    print('wrote', os.path.join(OUT, 'manifest.json'))


if __name__ == '__main__':
    main()
