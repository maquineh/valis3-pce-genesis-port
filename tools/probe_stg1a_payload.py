#!/usr/bin/env python3
"""Inspect aligned regions in the logical 40-sector STG1A user-data block."""
from collections import Counter
from pathlib import Path
import struct

from cd_data import read_mode1_user_sectors


TRACK = Path('build/extracted/data/track_02.bin')
SECTOR = 304
GRID = 0x600
CELLS = GRID // 2

track = TRACK.read_bytes()
block = read_mode1_user_sectors(track, SECTOR, 40)
if block[:5] != b'STG1A':
    raise ValueError('track-2 sector 304 is not STG1A')

print('STG1A logical block: sector %d, %d user-data bytes' %
      (SECTOR, len(block)))
for off in range(0, len(block), 0x800):
    chunk = block[off:off + 0x800]
    print('+$%05X zero %4d/%d distinct %3d first %s' %
          (off, chunk.count(0), len(chunk), len(set(chunk)), chunk[:8].hex()))

for off in (0x29F0, 0x2A00, 0x2800, 0x3000, 0x4000, 0x10000):
    if off + GRID > len(block):
        continue
    words = struct.unpack_from('<%dH' % CELLS, block, off)
    tiles = [word & 0x0FFF for word in words]
    palettes = [word >> 12 for word in words]
    print('candidate +$%05X: tile min $%03X max $%03X distinct %d top %s' %
          (off, min(tiles), max(tiles), len(set(tiles)),
           [(hex(tile), count) for tile, count in Counter(tiles).most_common(5)]))
    print('   palettes', dict(sorted(Counter(palettes).items())))
