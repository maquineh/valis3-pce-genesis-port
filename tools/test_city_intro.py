"""Boot CITY, verify visible prologue video, skip it and walk down the street."""
import argparse
import ctypes as ct
from pathlib import Path
import re
import sys

import test_megacd_libretro as harness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)

    def symbol(module, name):
        table = (args.artifacts / 'build' / (module + '.mmd.elf.sym')).read_text()
        match = re.search(r'^([0-9a-fA-F]+)\s+[bB]\s+' + name + r'$', table, re.M)
        if not match:
            raise ValueError(f'Missing {module} symbol {name}')
        return int(match[1], 16) & 0xffff

    scene = symbol('ipx', 'next_module')
    xpos = symbol('stage1', 'xpos')
    room = symbol('stage1', 'room')
    visible = set()
    positions = {}
    module = None

    def before(core, frame):
        nonlocal module
        if frame < 2350:
            return
        # Genesis Plus GX stores main RAM as native 16-bit words.
        ram = core.retro_get_memory_data(2)
        module = ct.c_uint8.from_address(ram + (scene ^ 1)).value
        if frame in (3500, 3700):
            assert module == 2, f'Opening did not hand control to CITY (module {module})'
            assert ct.c_uint16.from_address(ram + room).value == 0
            positions[frame] = ct.c_uint16.from_address(ram + xpos).value

    def after(frame, video):
        if video is None or frame % 10:
            return
        if (module == 13 and 2450 <= frame < 3000) or (module == 2 and frame >= 3500):
            width, height, pitch, fmt, pixels = video
            size = width * (4 if fmt == 1 else 2)
            if any(any(pixels[y*pitch:y*pitch+size]) for y in range(0, height, 8)):
                visible.add(module)

    sys.argv = ['game', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--frames', '3800', '--no-audio-file', '--expect-video', 'ntsc',
                '--event', '600:start:4', '--event', '2250:start:4', '--event', '3000:start:15',
                '--event', '3510:right:45', '--capture', '2820', '--capture', '3500',
                '--capture', '3700']
    harness.main(before, after)
    assert visible == {13, 2}, f'Expected visible STORY06 and CITY, got {visible}'
    assert positions[3700] > positions[3500], positions
    print('Visible STORY06, START skip and street movement verified', positions)


if __name__ == '__main__':
    main()
