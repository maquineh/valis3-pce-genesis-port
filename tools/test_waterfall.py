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
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    saved=None
    restored=False
    symbols=(args.artifacts/'build/stage2a2.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_y','stage_combat'))
    fall=7
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    # Target a grass ledge on each jump. Wait for real landings after damage.
    route=[(112,2400),(64,2256),(96,2176),(168,2080),(80,1952),
           (146,1824),(64,1712),(80,1632),(120,1520),(100,1440),
           (100,1360),(182,1216),(192,1088),(112,966),(72,864),
           (152,736),(96,640),(96,544),(96,448),(60,336),(60,256),(88,176)]
    initial=route.copy()
    target=80
    hold=0
    ram=None
    rows=[]
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,image):
        nonlocal target,hold,saved,restored
        if n<2450:
            return
        w,h,pitch,fmt,raw=image
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        colors=np.count_nonzero(np.bincount(pixels.ravel()))
        word=lambda i: ctypes.c_uint16.from_address(ram+i).value
        rows.append((n,colors,word(player),word(player+2)+16+word(cam),word(player+6),
                     word(cam),ctypes.c_uint8.from_address(ram+(hp^1)).value))
        scene=ctypes.c_uint8.from_address(ram+(0xf500^1)).value
        rows[-1]+= (scene,)
        if n%100==0:
            gx.write_png(args.output/f'frame-{n}.png',image)
        if n<3100 or scene!=fall:
            return
        _,_,x,feet,ground,_,_,_=rows[-1]
        if args.resume and not saved and ground and feet==2080:
            saved=rows[-1]
            for delay,key in [(1,'start'),(341,'down'),(361,'start')]:
                keys.update((n+delay+i,gx.BUTTONS[key]) for i in range(4))
            return
        if saved and not restored:
            if n<saved[0]+390 or colors<10 or not ground:
                return
            assert (x,feet,rows[-1][6])==(saved[2],saved[3],saved[6]),(saved,rows[-1])
            restored=True
        if ground and feet==2496:
            route[:]=initial
        if ground:
            while route and feet<=route[0][1]+6:
                route.pop(0)
            if not route:
                target=240
                if x==88 and feet==176:
                    hold=20
                    keys.add((n+1,gx.BUTTONS['b']))
            else:
                target=route[0][0]-8
                hold=34
        if x!=target:
            keys.add((n+1,gx.BUTTONS['left' if x>target else 'right']))
        if hold:
            keys.add((n+1,gx.BUTTONS['b']))
            hold-=1
        if n%16==0:
            keys.add((n+1,gx.BUTTONS['a']))
    events=['600:start:4','2100:right:4','2250:start:4','2450:right:486',
            '2494:start:3','2519:b:15','2642:b:15','2754:b:15','2866:b:15']
    sys.argv=['waterfall','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','6200','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene')
    stage=[r for r in rows if r[0]>=3100 and r[7]==fall]
    print('peak',max(r[1] for r in rows),'last',stage[-1],'next',route[:1],
          'landings',sorted({r[3] for r in stage if r[4]}))
    assert max(r[1] for r in rows)<=61
    if args.resume:
        assert restored and any(r[7]==1 and r[0]>saved[0] for r in rows)
    assert any(r[3]==192 and r[5]==32 and r[2]>=220 for r in stage)
    assert not route and stage[-1][6]>0
    assert any(r[7]==4 and r[0]>stage[-1][0] for r in rows)


if __name__=='__main__':
    main()
