"""Run the late-stage rooms and measure rendered color counts."""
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
    parser.add_argument("--room", type=int, choices=range(1,5), default=1)
    parser.add_argument("--exit",action="store_true")
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage3a.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_x','stage_combat'))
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
        rows.append((n,colors,word(player),word(player+2)+16,word(player+6),
                     word(cam),ctypes.c_uint8.from_address(ram+(hp^1)).value,ctypes.c_uint8.from_address(ram+0xf501).value))
        if n in (2450,2500,2560,2600,2680,2800):
            gx.write_png(args.output/f'frame-{n}.png',image)
    events=['600:start:4','2250:start:4','2450:right:235','2484:b:5']
    if args.exit:
        events=['600:start:4','2250:start:4','2450:right:54','2650:right:125','3030:right:64']
    if args.room==3:
        if args.exit:
            events[2:4]=["2450:right:57","2650:right:122"]
        events.append("2726:b:4" if args.exit else "2580:b:4")
    if args.room==4 and args.exit:
        events[2:4]=["2450:right:70","2480:b:4","2650:right:111"]
    events += [f'{2100+20*i}:left:4' for i in range(8-args.room)]
    events += [f'{n}:a:2' for n in range(2450,3080 if args.exit else 2750,19)]
    sys.argv=['late','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','3270' if args.exit else '2850','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene')
    print("peak",max(r[1] for r in rows),"scenes",sorted({r[-1] for r in rows}))
    assert max(r[1] for r in rows)<=61
    assert rows[0][-1]==21+args.room
    assert any(r[5]==256 for r in rows)
    if args.exit:
        assert (10,24,26,1)[args.room-1] in {r[-1] for r in rows}
if __name__=="__main__":
    main()
