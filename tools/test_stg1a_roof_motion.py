"""Measure STG1A fire and arena timing on the US disc using controller input."""
import argparse
from pathlib import Path
import struct

from stg1a_roof_route import ROOF_EVENTS
from test_stage_physics_integration import check, run_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    symbols = (args.artifacts / 'build/stage1a.mmd.elf.sym').read_text()
    addr = {cols[2]: int(cols[0], 16) & 65535 for line in symbols.splitlines()
            if len(cols := line.split()) == 3 and cols[1] in ('b', 'B')}
    # Stop at the arena entrance to measure approach and repeated throws.
    events = ['600:start:4', '2230:left:4', '2255:left:4', '2280:left:4',
              '2325:start:4', *[e.replace("right:2893","right:2836") for e in ROOF_EVENTS if int(e.split(':')[0]) < 5400],
              '5376:down:1100']
    frames = [4525, 4575, 5435, 5499, 5563, 5572, 5582, 5659, 5750, 5751, 5760, 5770, 5838, 5947, 6459]
    folder = run_case(args, 'motion', args.output/'save', events, frames, 6540)

    def word(frame, sym, offset=0):
        data = (folder/f'ram_{frame}.bin').read_bytes()
        return struct.unpack_from('<H', data, addr['roof_'+sym]+offset)[0]

    def orb(f):
        return word(f,'orb_x') - word(f,'boss'), word(f,'orb_y')

    check(word(4525,'fire',2) == 123, 'first flame centre 53 px above feet')
    check(word(5435,'boss',4) == 61, 'arena lead-in')
    check(orb(5435) == orb(5499) == (-21,134), '64-frame orbit')
    check([word(f,'boss_q4') for f in (5435,5499,5563,5750)] ==
          [1992*16-4*t for t in (1,65,129,316)], 'quarter-pixel approach')
    check(orb(5751) == orb(5838) == (8,114), '87-frame repeated throw')
    check(orb(5770)[0] - orb(5760)[0] == -19 and
          orb(5770)[1] - orb(5760)[1] == 10, 'diagonal shot speed')
    check(all(word(f,'boss') == 1913 for f in (5751,5947,6459)),
          'boss holds throwing distance without scripted side changes')


if __name__ == '__main__':
    main()

