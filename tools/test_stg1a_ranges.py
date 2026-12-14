"""US Genesis Plus GX integration check for party ranges and beetle pursuit."""
import argparse
import ctypes as ct
from pathlib import Path
import struct
import sys

import test_megacd_libretro as retro



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--actor',type=int,choices=[0,1,2],required=True)
    parser.add_argument('--guard',action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'

    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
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
