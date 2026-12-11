"""Analyse each stage segment header and scan candidate 0x600-byte regions.

Every 40-sector block starts with a frame header, a short parameter area and
an ASCII stage label ("STG1A", "STG2A", ...).  The first parameter is a
sequence number 00..09, so the disc literally enumerates the ten stage
segments. This tool prints the headers and then scans aligned 0x600-byte
regions for a tile-index concentration heuristic. A hit is only a candidate:
no scanned region has been verified against a captured gameplay BAT.
"""
from cd_data import read_mode1_user_sectors

TRACK = 'build/extracted/data/track_02.bin'
GRID = 0x600
CELLS = 768

b = open(TRACK, 'rb').read()

# (sector, label) - read straight off the disc
BLOCKS = [
    (304, 'STG1A'), (344, 'STG2A'), (384, 'STG2B'), (424, 'STG2C'),
    (464, 'STG3A'), (504, 'STG3B'), (544, 'STG4A'), (584, 'STG4B'),
    (624, 'STG4C'), (664, 'STG5A'),
]

print('%-6s %-8s %-9s %s' % ('sect', 'label', 'file', 'header parameters'))
for sec, label in BLOCKS:
    raw = read_mode1_user_sectors(b, sec, 40)
    # label starts after a 2-byte code and a 1-byte flag
    li = raw.find(label.encode())
    params = raw[li + len(label) + 10:li + len(label) + 26] if li >= 0 else b''
    print('%6d %-8s $%06X  %s' % (sec, label, sec * 2352, params.hex()))
print()

print('candidate 0x600 regions (heuristic: tiles concentrated in $200-$2FF):')
for sec, label in BLOCKS:
    block = read_mode1_user_sectors(b, sec, 40)
    found = []
    off = 0
    while off + GRID <= len(block):
        n = 0
        distinct = set()
        for i in range(CELLS):
            w = block[off + i * 2] | (block[off + i * 2 + 1] << 8)
            t = w & 0xFFF
            if 0x200 <= t <= 0x2FF:
                n += 1
            distinct.add(t)
        conc = n / CELLS
        if conc >= 0.15 and len(distinct) >= 40:
            found.append((off, conc, len(distinct)))
        off += GRID
    print('  %-8s sector %3d logical $00000-$%05X : %d candidates'
          % (label, sec, len(block) - 1, len(found)))
    for off, conc, d in found[:8]:
        print('        +$%05X concentration=%.2f distinct=%d' % (off, conc, d))
