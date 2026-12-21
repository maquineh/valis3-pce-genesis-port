"""Run the coast-to-waterfall route with real inputs, including the upper exit."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--pal',action='store_true')
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage2a2.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_y','stage_combat'))
    ram=None
    rows=[]
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,image):
        if n<2450:
            return
        w,h,pitch,fmt,raw=image
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        colors=np.count_nonzero(np.bincount(pixels.ravel()))
        word=lambda i: ctypes.c_uint16.from_address(ram+i).value
        rows.append((n,colors,word(player),word(player+2)+16+word(cam),word(player+6),
                     word(cam),ctypes.c_uint8.from_address(ram+(hp^1)).value))
        if n in (2920,2930,2940,3100,3170,3200,3240,3270,3300,3325,3340,3370,3400,3425,3440,3550,3610):
            gx.write_png(args.output/f'frame-{n}.png',image)
    events=['600:start:4','2100:right:4','2250:start:4','2450:right:486',
            '2494:start:3','2519:b:15','2642:b:15','2754:b:15','2866:b:15',
            '3100:right:40','3140:b:16','3175:b:16','3175:left:26',
            '3210:b:16','3210:left:18','3245:b:16','3245:right:1','3245:a:2','3246:left:1','3280:b:16','3280:right:46',
            '3325:b:16','3360:b:16','3360:right:18','3395:b:16','3430:right:16']
    sys.argv=['waterfall','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','3650','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp')
    stage=[r for r in rows if 3100<=r[0]<3438]
    print('peak',max(stage,key=lambda r:r[1]),'landings',sorted({r[3] for r in stage if r[4]}))
    assert max(r[1] for r in rows)<=61
    assert {472,408,376,312,248,200,136,88} <= {r[3] for r in stage if r[4]==1}
    assert stage[-1][2]>=216 and stage[-1][-1]>0


if __name__=='__main__':
    main()
