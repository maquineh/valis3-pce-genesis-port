"""Check a loaded STAGE1.MMD room in raw Genesis Plus GX 1.7.6 states.

Use test_megacd_libretro.py --capture-state 2500 after a positioned Continue
(600:start:4, 2230:down:4, 2270:start:4). Cover street x=32 and 700, roof
x=1312 and late x=2080 on each region. Pass the matching --artifacts folder
and one or more state files. Capture after loading, before dialogue overlays.
"""
import argparse
from pathlib import Path
import struct


GFX = Path(__file__).resolve().parents[1] / 'game/res/gfx'
ROOMS = ('street', 'meeting', 'fall', 'roof', 'late', 'boss')
RAM, VRAM, CRAM, REGS = 0x10, 0x12425, 0x22425, 0x22525


def symbols(path):
    return {v[2]: int(v[0], 16) & 0xffff for line in path.read_text().splitlines()
            if len(v := line.split()) == 3 and v[1] in ('b', 'B')}


def compare(label, actual, expected):
    if actual != expected:
        i = next(i for i, (got, want) in enumerate(zip(actual, expected)) if got != want)
        raise AssertionError(f'{label}[{i}] = {actual[i]:04x}, expected {expected[i]:04x}')


def check_state(state, city, kernel):
    assert state[:16] == b'GENPLUS-GX 1.7.6', 'expected a raw GX 1.7.6 state'
    assert state[RAM + (kernel['next_module'] ^ 1)] == 2, 'expected STAGE1.MMD'
    assert state[REGS + 1] & 0x40, 'display disabled during capture'

    def word(key):
        return struct.unpack_from('<H', state, RAM + city[key])[0]

    room = ROOMS[word('room')]
    pack = (GFX / f'city_{room}.bin').read_bytes()
    # GX stores 9-bit CRAM entries in host order. The BIOS cache may differ.
    colors = struct.unpack_from('>64H', pack, 6)
    expected = tuple(((v >> 1) & 7) | ((v >> 2) & 56) | ((v >> 3) & 448)
                     for v in colors)
    compare('CRAM', struct.unpack_from('<64H', state, CRAM), expected)

    # ROOF has its own palette, but streams the first columns of the LATE map.
    if room == 'roof':
        pack = (GFX / 'city_late.bin').read_bytes()
    columns, tiles = struct.unpack_from('>HH', pack)
    rows = 32 if room == 'fall' else 28
    assert (word('map_columns'), word('rows')) == (columns, rows)
    compare('patterns', struct.unpack_from(f'<{tiles * 16}H', state, VRAM),
            struct.unpack_from(f'>{tiles * 16}H', pack, 134))

    back = 134 + tiles * 32 + 128 * 2
    plane_b = (state[REGS + 4] & 7) << 13
    plane_a = (state[REGS + 2] & 0x38) << 10
    count = 64 * rows
    compare('plane B', struct.unpack_from(f'<{count}H', state, VRAM + plane_b),
            struct.unpack_from(f'>{count}H', pack, back))

    # The pack stores columns. The 64-column VRAM ring stores rows.
    front = back + count * 2
    first = word('camera_cell')
    assert first + 32 <= columns, 'camera outside room'
    plane = struct.unpack_from(f'<{count}H', state, VRAM + plane_a)
    for col in range(first, first + 32):
        compare(f'plane A column {col}', plane[col % 64::64],
                struct.unpack_from(f'>{rows}H', pack, front + col * rows * 2))
    return room


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('states', type=Path, nargs='+')
    args = parser.parse_args()
    build = args.artifacts / 'build'
    city = symbols(build / 'stage1.mmd.elf.sym')
    kernel = symbols(build / 'ipx.mmd.elf.sym')
    for path in args.states:
        room = check_state(path.read_bytes(), city, kernel)
        print(f'PASS {room} {path}')


if __name__ == '__main__':
    main()
