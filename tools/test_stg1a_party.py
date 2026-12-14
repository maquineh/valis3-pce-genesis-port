"""US Genesis Plus GX integration check for party attacks and rooftop respawn."""
import argparse
import ctypes as ct
from pathlib import Path
import struct
import sys

import test_megacd_libretro as retro
from stg1a_pointer import RoofPointer


def verify_attacks(path):
    import wave
    import numpy as np
    from scipy.signal import correlate, resample_poly

    root = Path(__file__).resolve().parents[1]/'build/stg1a-rooftops-20261212'
    with wave.open(str(path)) as stream:
        mix = np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2')
        mix = mix.reshape(-1,2).mean(1)
    # Compare the full in-game mix against the isolated original PSG.
    for tick,actor,start in ((4393,1,14.85),(4643,2,3.85),(4903,0,3.85)):
        raw = np.fromfile(root/f'party23a{actor}/pcm.raw', dtype='<i2')
        raw = raw.reshape(-1,2).mean(1)
        j = round(start*48000/59.83)
        sample = resample_poly(raw[j:j+(8200 if actor==1 else 5450)],147,160)
        window = mix[(tick-4)*736:(tick+17)*736]
        index = correlate(window,sample,'valid').argmax()
        score = np.corrcoef(window[index:index+len(sample)],sample)[0,1]
        assert score > 0.70 and abs(index/736-4)<1, (actor,score,index)
        print('Attack',actor,'correlation',round(score,3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--powered', action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'
    ptr = RoofPointer(syms)
    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    events = ['600:start:4','2230:left:4','2255:left:4','2280:left:4','2340:start:4',
              '2540:right:1550','2790:up:400','2580:a:1','2600:b:10']
    for t in (4240,4500,4760):
        events.extend([f'{t}:a:3',f'{t}:y:3',f'{t+143}:a:1'])
    events.extend(['4950:right:725','5160:b:19','5265:b:18','5332:b:19'])
    samples = {}
    def before(core, frame):
        if frame < 4210:
            return
        ram = ct.string_at(core.retro_get_memory_data(2),65536)
        def word(name, delta=0):
            return struct.unpack_from('<H',ram,addresses[name]+delta)[0]
        if frame == 4935:
            ptr.click(core,(248*4,160*4),(1280,896))
        if args.powered and frame==4620:
            ct.c_ubyte.from_address(core.retro_get_memory_data(2)+0xf505).value=2
        hero=ram[addresses['hero']^1]
        samples[frame]=(hero,word('roof_open'),struct.unpack_from('<H',ram,0xf51e)[0],
                        ram[0xf506],[(word('bolts',i+2),ram[(addresses['bolts']+i+6)^1],ram[(addresses['bolts']+i+7)^1]) for i in range(0,48,8)])
    sys.argv = ['test','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--frames','5700',
                '--script-only']
    for event in events:
        sys.argv.extend(['--event',event])
    for n in (4210,4315,4385,4396,4450,4647,4658,4730,4908,5120,5240,5420,5530,5660):
        sys.argv.extend(['--capture',str(n)])
    retro.main(before_frame=before)
    verify_attacks(args.output/'audio.wav')
    assert [samples[t][0] for t in (4210,4315,4647,4908)]==[0,1,2,0]
    shots=[(y,d) for y,t,d in samples[4658][4] if t]
    print('shots',shots)
    assert shots[0][0]-shots[1][0]==256
    assert [d for _,d in shots]==([2,2,4] if args.powered else [2,2])
    if args.powered:
        assert shots[2][0]<shots[1][0]
    assert samples[4940][1]&8
    assert any(a[2]&8 for a in samples.values())
    assert any(a[3]==2 and not a[1] and not a[2]&8 for a in samples.values())
    print('PASS: party cycle, bolt directions and fresh stars after death')


if __name__=='__main__':
    main()
