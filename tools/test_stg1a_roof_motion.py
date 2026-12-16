"""Measure STG1A fire and arena timing on the US disc using controller input."""
import argparse
from pathlib import Path
import struct

from stg1a_roof_route import approach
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
              '2325:start:4', *approach(stop=5406),
              '5406:down:1100']
    frames = [4555, 4605, 5465, 5529, 5593, 5602, 5612, 5689, 5780, 5781, 5790, 5800, 5868, 5977, 6489]
    folder = run_case(args, 'motion', args.output/'save', events, frames, 6570)

    def word(frame, sym, offset=0):
        data = (folder/f'ram_{frame}.bin').read_bytes()
        return struct.unpack_from('<H', data, addr['roof_'+sym]+offset)[0]

    def orb(f):
        return word(f,'orb_x') - word(f,'boss'), word(f,'orb_y')

    check(word(4555,'fire',2) == 123, 'first flame centre 53 px above feet')
    check(word(5465,'boss',4) == 61, 'arena lead-in')
    check(orb(5465) == orb(5529) == (-21,134), '64-frame orbit')
    check([word(f,'boss_q4') for f in (5465,5529,5593,5780)] ==
          [1992*16-4*t for t in (1,65,129,316)], 'quarter-pixel approach')
    check(orb(5781) == orb(5868) == (8,114), '87-frame repeated throw')
    check(orb(5800)[0] - orb(5790)[0] == -19 and
          orb(5800)[1] - orb(5790)[1] == 10, 'diagonal shot speed')
    check(all(word(f,'boss') == 1913 for f in (5781,5977,6489)),
          'boss holds throwing distance without scripted side changes')


if __name__ == '__main__':
    main()

