"""Play Stage 1 boss solo on GX NTSC. Controller inputs only, no RAM writes."""
import argparse
import ctypes as ct
from pathlib import Path
import sys

import test_megacd_libretro as gx
from stg1a_roof_route import approach


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--actor', choices=['cham', 'valna'], required=True)
    args = parser.parse_args()
    actor = 1 if args.actor == 'cham' else 2
    symbols = (args.artifacts/'build/stage1a.mmd.elf.sym').read_text()
    addr = {p[2]: int(p[0],16)&65535 for line in symbols.splitlines()
            if len(p := line.split()) == 3 and p[1] == 'b'}
    ram = None
    hits = []
    previous = 80
    facing = 1
    goal = 1992
    move_until = 0
    start = 5395 + 132*actor

    def word(name, offset=0):
        return ct.c_uint16.from_address(ram+addr[name]+offset).value

    def before(core, n):
        nonlocal ram
        if n == 2300:
            ram = core.retro_get_memory_data(2)

    def after(n, image):
        nonlocal previous, facing, goal, move_until
        if n < start or previous == 0:
            return
        hp = word('roof_boss', 6)
        # The rescue restores Yuko on the exact update that ends combat.
        if hp:
            assert ct.c_uint8.from_address(ram+(addr['hero']^1)).value == actor
        assert 0 <= hp <= previous
        if hp < previous:
            hits.append((n, previous-hp))
            previous = hp
        x = word('roof_boss')
        if n > start+94 and hp and x != goal and x in (1808,2032):
            player = word('stage1a_wave') - (44 if actor==1 else 16)*facing
            goal = x
            facing = 1 if goal>player else -1
            move_until = n + 1 + round((abs(goal-player)-34)/1.5)

    original = gx.event_pressed

    def control(events, n, key):
        if n < start+94:
            return original(events,n,key)
        if not previous:
            return False
        direction = gx.BUTTONS['right' if facing>0 else 'left']
        if n < move_until:
            return key == direction
        return (n-start-95)%24 == 0 and key in (gx.BUTTONS['a'],direction)

    events = ['600:start:4','2230:left:4','2255:left:4','2280:left:4','2325:start:4']
    events += [e for e in approach(stop=5395) if not e.startswith('5408:')]
    for i in range(actor):
        t = 5395+132*i
        events.extend([f'{t}:a:2', f'{t}:y:2'])
    events.extend([f'{start}:right:94', f'{start+11}:up:24'])
    sys.argv = ['test','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--script-only',
                '--frames','8300','--no-audio-file']
    for e in events:
        sys.argv.extend(['--event',e])
    gx.event_pressed = control
    try:
        gx.main(before_frame=before, after_frame=after)
    finally:
        gx.event_pressed = original
    assert previous == 0 and sum(d for _,d in hits)==80
    assert min(b[0]-a[0] for a,b in zip(hits,hits[1:])) == 24
    assert all(d in (3,4) for _,d in hits[:-1]) if actor==1 else all(d==2 for _,d in hits)
    (args.output/'hits.csv').write_text('frame,damage\n'+''.join(f'{n},{d}\n' for n,d in hits))
    print('PASS',args.actor,len(hits),'hits',hits[0],hits[-1])


if __name__ == '__main__':
    main()
