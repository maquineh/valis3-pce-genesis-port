"""Reindex the packed PCE windows in place in separate build inputs."""
from pathlib import Path
import struct

gfx = Path(__file__).resolve().parents[1] / 'game/res/gfx'


def recolor(data, offset, mapping):
    source = data[offset:offset+32].hex()
    result = source.translate(str.maketrans(mapping))
    assert len(source) == 64 and all((a == '0') == (b == '0') for a,b in zip(source,result))
    data[offset:offset+32] = bytes.fromhex(result)


def window(name, base, lines, changes):
    data = bytearray((gfx / ('stage1a_' + name + '.bin')).read_bytes())
    for pos in range(0, lines*80, 2):
        cell, = struct.unpack_from('>H', data, pos)
        index = (cell & 2047) - base
        if index in changes:
            struct.pack_into('>H', data, pos, (cell & ~0x6000) | changes[index] << 13)
    return data


def hp_stripes(data, offset, colors, blank):
    # MD USA Window tile 1478. Preserve each PCE bank's separator index.
    dark, mid, light = colors
    for row, ink in enumerate((dark, mid, light, light, mid, mid, dark)):
        start = offset + row * 4
        data[start:start+4] = bytes.fromhex((ink * 3 + blank) * 2)


def main():
    # Encounter. Transparent glyphs use actor colors. Preserve opaque black
    # on the clock and labels where the captor crosses behind the window.
    one = window('room1_window', 1280, 4, dict.fromkeys([1,2,8,9],3))
    for index in (1,2,8):
        recolor(one,320+index*32,{'c':'3','d':'f'})
    hp_stripes(one, 320+3*32, '16f', '0')
    recolor(one,320+9*32,{'2':'7'})
    (gfx/'script_meeting.bin').write_bytes(one)

    # Descent. Both banks need opaque backgrounds. Late line 0 offers
    # blue, light blue and white and has the same solid black at F.
    cells = window('room2_native_hud_maps',1364,12,dict.fromkeys((33,34,35,40,75,76,77,86),0))
    tiles = bytearray((gfx/'stage1a_room2_native_hud_tiles.bin').read_bytes())
    for index in (33,34,40,51,52,53,62):
        recolor(tiles,index*32,{'9':'2'})
    hp_stripes(tiles, 35*32, 'dac', 'f')
    # The M and P are also used by TIME and P. Keep the clock on
    # the same line as the labels. MP retains the original green.
    clock = bytearray((gfx/'stage1a_clock_tiles.bin').read_bytes())
    for digit in range(10):
        recolor(clock,1280+digit*32,{'9':'2'})
    (gfx/'script_clock.bin').write_bytes(clock)
    (gfx/'script_descent.bin').write_bytes(tiles)
    (gfx/'script_windows.bin').write_bytes(cells)


if __name__ == '__main__':
    main()
