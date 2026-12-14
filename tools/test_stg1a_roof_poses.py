"""Exercise low cuts in both directions and a moving air attack on US NTSC."""
import argparse
from pathlib import Path
import re
import struct

from test_stage_physics_integration import check, run_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    symbols = (args.artifacts / 'build/stage1a.mmd.elf.sym').read_text()
    wave = int(re.search(r'^([\da-f]+) [bB] stage1a_wave$', symbols, re.M)[1], 16) & 65535
    events = ['600:start:4', '2230:left:4', '2255:left:4', '2280:left:4',
              '2340:start:4', '2540:right:1690', '2790:up:400', '2580:a:1', '2600:b:10',
              '4230:down:50', '4240:a:1', '4300:b:20', '4300:right:40',
              '4315:a:1', '4370:left:40', '4370:down:40', '4380:a:1']
    captures = run_case(args, 'poses', args.output / 'save', events,
                        range(4234, 4412, 4), 4420)

    def shot(frame):
        ram = (captures / f'ram_{frame}.bin').read_bytes()
        x, y = struct.unpack_from('<hh', ram, wave)
        # Genesis Plus GX swaps adjacent bytes in 68000 RAM.
        check(ram[wave+4] > 0, f'active wave on frame {frame}')
        return x, y, ram[wave+9]

    for frame, direction in ((4246, 1), (4386, -1)):
        x, y, low = shot(frame)
        check(low and y == 188 and shot(frame+4)[0] == x+8*direction,
              f'low attack direction {direction}')
    x, y, low = shot(4318)
    check(not low and y < 160 and shot(4322)[0] == x+8, 'air attack above roof')


if __name__ == '__main__':
    main()
