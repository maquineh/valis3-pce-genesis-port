"""US Genesis Plus GX integration check for star reveal, blink and expiration."""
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
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output directory')
    syms = args.artifacts/'build/stage1a.mmd.elf.sym'

    addresses = {p[2]: int(p[0],16) & 65535 for line in syms.read_text().splitlines()
                 if len(p := line.split()) == 3 and p[1] == 'b'}
    events=['600:start:4','2230:left:4','2255:left:4','2280:left:4','2340:start:4',
            '2540:right:1550','2790:up:400','2580:a:1','2600:b:10',
            '4220:right:108','4332:a:1']
    samples={}
    def before(core, frame):
        if frame<4329: return
        ram=(ct.c_ubyte*65536).from_address(core.retro_get_memory_data(2))
        def word(name):
            return struct.unpack_from('<H',ram,addresses[name])[0]
        samples[frame]=(word('stage1a_wave'),word('roof_open'),ram[addresses['reward_age']^1],
                        struct.unpack_from('<H',ram,0xf51e)[0],ram[0xf502])
    sys.argv=['test','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--frames','4650',
              '--script-only','--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    for n in (4332,4340,4355,4360,4525,4526,4527,4590):
        sys.argv.extend(['--capture',str(n)])
    retro.main(before_frame=before)
    print([(n,samples[n]) for n in range(4332,4360,3)])
    start=next(t for t,v in samples.items() if v[1]&8)
    assert samples[start-1][0]<238<=samples[start][0]
    assert all(samples[start+i][2]==min(i,240) for i in range(260))
    assert all(not v[3]&8 and v[4]==samples[start][4] for v in samples.values())
    from PIL import Image
    def green(n):
        with Image.open(args.output/f'frame_{n}.png') as image:
            pixels=image.convert('RGB').crop((188,152,204,168))
            return any(g>max(r,b)+50 for r,g,b in (pixels.getpixel((x,y)) for x in range(16) for y in range(16)))
    assert [green(n) for n in (4332,4360,4526,4527,4590)]==[False,True,True,False,False]
    print('PASS: star opened on wave contact',start,'and expired without granting MP')

if __name__=='__main__':
    main()
