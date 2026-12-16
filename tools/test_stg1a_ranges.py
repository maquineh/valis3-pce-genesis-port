"""Genesis Plus GX integration check for party ranges and beetle pursuit."""
import argparse
import ctypes as ct
from pathlib import Path
import struct
import sys

import test_megacd_libretro as retro



def check_reverse(args, addresses):
    """Walk left until beetle 2 exits to the right, then approach again."""
    pal = args.reverse == 'pal'
    turn, back, jump = (4729, 4854, 4991) if pal else (4758, 4908, 5072)
    events = ['600:start:4', '2230:left:4', '2255:left:4', '2280:left:4',
              '2325:start:4', '2540:right:1260' if pal else '2540:right:1550',
              '2790:up:400', '2580:a:1', '2600:b:10']
    for t in ((4010, 4190) if pal else (4240, 4410))[:args.actor]:
        events.extend([f'{t}:a:3', f'{t}:y:3'])
    events.extend([f'4580:right:{turn-4580}', '4702:b:16' if pal else '4726:b:19',
                   f'{turn}:left:{back-turn}', f'{back}:right:{192 if pal else 230}',
                   f'{jump}:b:{16 if pal else 19}'])
    states = []
    def before(core, frame):
        if frame < 4580:
            return
        base = core.retro_get_memory_data(2)
        hero = ct.c_ubyte.from_address(base + (addresses['hero'] ^ 1)).value
        assert hero == args.actor, (frame, hero)
        actor = ct.string_at(base + addresses['roof_actors'], 8)
        x, y, age, hp = struct.unpack('<hhHH', actor)
        if not states or bool(hp) != bool(states[-1][-1]):
            states.append((frame, x, y, age, hp))
        if len(states) == 4 and frame == states[-1][0] + 1:
            assert x < states[-1][1] and y == 192, (frame, x, y)

    sys.argv = ['test', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--frames', '5170',
                '--script-only', '--no-audio-file', '--expect-video', args.reverse]
    for event in events:
        sys.argv.extend(['--event', event])
    retro.main(before_frame=before)
    assert [v[-1] for v in states] == [0, 2, 0, 2], states
    _, first, exit_frame, returned = states
    assert first[0] == turn and turn < exit_frame[0] < back, states
    assert 320 <= exit_frame[1] <= 335 and exit_frame[2:4] == (192, 0), states
    assert back < returned[0] < 5168 and returned[2] == 192, states
    # A PAL video frame can include one extra source update at walking speed.
    assert 1 <= returned[3] <= (2 if pal else 1) and returned[1]+returned[3] == 441, states
    # PCE back30j first activation at 2215, return at 2567.
    if not pal:
        assert returned[0]-first[0] == 352, states
    print('PASS: reverse and re-entry', args.reverse, args.actor, states)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--actor',type=int,choices=[0,1,2],required=True)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--guard',action='store_true')
    mode.add_argument('--reverse',choices=('ntsc','pal'),help='Check lateral exit and re-entry')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'

    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    if args.reverse:
        return check_reverse(args, addresses)
    events=['600:start:4','2230:left:4','2255:left:4','2280:left:4','2340:start:4',
            '2540:right:1550','2790:up:400','2580:a:1','2600:b:10',
            '4580:right:108','4690:down:35','4695:a:1',
            '4770:b:16','4780:a:1','4870:right:120','4895:b:19']
    for t in (4240,4410)[:args.actor]:
        events.extend([f'{t}:a:3',f'{t}:y:3'])
    samples={}
    phases=[]
    def before(core, frame):
        if frame<4690: return
        guard=addresses['roof_actors']+10
        base=core.retro_get_memory_data(2)
        if args.guard and frame in (4690,4770):
            # Same horizontal separation, first on the roof and then up high.
            ct.memmove(base+guard,struct.pack('<hhHHH',244,208 if frame==4690 else 168,80,12,0),10)
        # Simulate a lethal hit after the first natural fall and return.
        if frame==5750 and not args.guard:
            ct.memmove(base+addresses['roof_actors']+6,struct.pack('<HH',0,18),4)
        ram=ct.string_at(base,65536)
        def pos(name):
            return struct.unpack_from('<hh',ram,addresses[name])
        def byte(name,k=0):
            return ram[(addresses[name]+k)^1]
        if not args.guard:
            phase=tuple(byte('roof_motion',i) for i in (3,4,5))
            if (phase[1] in (50,100) and (not phases or phases[-1][1]!=phase[0])):
                phases.append((frame,*phase,pos('roof_actors')))
        samples[frame]=(byte('hero'),byte('roof_open',1),pos('stage1a_wave'),byte('stage1a_wave',5),
                        pos('bolts'),pos('stage1a_type2'),pos('roof_actors'),byte('roof_motion',5),struct.unpack_from('<H',ram,guard+6)[0],struct.unpack_from('<H',ram,guard-4)[0])
    sys.argv=['test','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--frames','5800',
              '--script-only','--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    for n in (4710,4718,4796,4802,4980,5000,5030,5070,5100,5350,5400,5500,5600):
        sys.argv.extend(['--capture',str(n)])
    retro.main(before_frame=before)
    for n in (4696,4709,4718,4781,4794,4802,4980,5000,5030,5070,5100,5350,5400,5500,5600):
        print(n,samples[n])
    assert samples[4696][0]==args.actor
    if args.guard:
        for n in (4695,4780):
            health=[samples[t][8] for t in range(n,n+35)]
            assert health[0]==12 and min(health)<12, (n,health)
        print('PASS: low and air hits against guard',args.actor)
        return
    assert bool(samples[4718][1]&8)==(args.actor==0)
    assert samples[4802][1]&8
    if args.actor==0:
        assert samples[4718][2]==(256,188) and samples[4781][2]==(212,158)
    elif args.actor==1:
        assert samples[4709][2:4]==((238,191),12)
        assert samples[4794][2:4]==((238,125),12)
    else:
        assert samples[4696][4]==(3400,3328)
    for index in (5,6):
        positions=[v[index] for v in samples.values() if v[index][0]]
        print('pursuit',index,len(positions),positions[-1:])
        assert len(positions)>100
        assert any(a[0]<b[0] for a,b in zip(positions,positions[1:]))
    fall=next(n for n,v in samples.items() if v[6][1]>=320)
    back=next(n for n,v in samples.items() if n>fall and v[9])
    assert samples[fall][9]==0 and samples[back][6]==(440,192)
    assert samples[back+1][6]==(439,192)
    assert any(back<n<5750 and phase==1 for n,phase,*_ in phases)
    assert samples[5749][9] and all(v[9]==0 for n,v in samples.items() if n>=5750)
    print('PASS: fall, return, renewed attack and no revival after lethal hit',fall,back)
    print('beetle phases',phases)
    assert [p[1] for p in phases[:5]] == [1,2,3,0,1], phases
    for prev,cur in zip(phases,phases[1:]):
        assert cur[0]-prev[0] >= prev[2]+1, phases
    print('PASS: low and aerial attacks, star reach and pursuit',args.actor)

if __name__=='__main__':
    main()
