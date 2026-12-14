"""US Genesis Plus GX integration check for party spells."""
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
    parser.add_argument('--actor',type=int,choices=[1,2],required=True)
    args = parser.parse_args()
    actor=args.actor
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'

    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    events=['600:start:4','2230:left:4','2255:left:4','2280:left:4','2340:start:4',
            '2540:right:1550','2790:up:400','2580:a:1','2600:b:10',
            '4240:a:3','4240:y:3','4600:up:1','4600:a:1',
            '4750:up:1','4750:a:1']
    if actor==2:
        events+=['4410:a:3','4410:y:3']
    samples={}
    def before(core, frame):
        if frame<4220: return
        ram=(ct.c_ubyte*65536).from_address(core.retro_get_memory_data(2))
        if frame==4220:
            ram[0xf502],ram[0xf507]=(3 if actor==1 else 4),7
        # Place a guard in the path of both spells. The test leaves all
        # subsequent motion, resistance, HP and spell collision to the game.
        guard=addresses['roof_actors']+10
        if frame==4600:
            struct.pack_into('<hhHHH',ram,guard,104,200,20,12,0)
        live=sum(ram[(addresses['flames']+i*6+5)^1] for i in range(4))
        hits=struct.unpack_from('<H',ram,addresses['roof_spell_hits'])[0]
        samples[frame]=(ram[addresses['fire_age']^1],live,hits,ram[0xf502],
                        ram[addresses['cast_frame']^1],ram[addresses['hero']^1],
                        struct.unpack_from('<hh',ram,addresses['flames']),
                        struct.unpack_from('<HH',ram,guard+4),ram[(addresses['ice_ticks']+1)^1])
    sys.argv = ['test','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--frames','4950',
                '--script-only','--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    for frame in (4610,4622,4630,4640,4650,4660,4672,4680,4700,4720,4755,4810):
        sys.argv.extend(['--capture',str(frame)])
    retro.main(before_frame=before)
    print([(n,samples[n]) for n in (4601,4627,4670,4700,4751,4925)])
    release=4600+(27 if actor==1 else 70)
    assert samples[4601][3:6]==(0,1,actor)
    assert samples[release-1][0]==0 and samples[release][:2]==(1,2*actor)
    assert not samples[4751][4]
    contact=next(n for n in range(release,4900) if samples[n][2]&2)
    print('guard contact', contact, samples[contact])
    if actor==1:
        assert samples[contact][8]==255
        assert samples[contact][7]==samples[contact+240][7]
        assert samples[contact][7][1]==12
        assert samples[contact+256][7][0]>samples[contact][7][0]
    if actor==2:
        assert samples[contact][7][1]==10
        assert samples[release+254][0]==255 and samples[release+255][0]==0
        xs=[samples[t][6][0] for t in range(release,release+254)]
        assert any(a>b for a,b in zip(xs,xs[1:])) and any(a<b for a,b in zip(xs,xs[1:]))
    print('PASS: cost, release, projectile count, insufficient MP and lifetime',actor)

if __name__=='__main__':
    main()
