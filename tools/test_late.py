"""Test STG3B. STG4A-C now have a continuous route in test_stage4.py."""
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
    parser.add_argument("--room", type=int, choices=(1,), default=1)
    parser.add_argument("--exit",action="store_true")
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage3b.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_x','stage_combat'))
    ram=None
    rows=[]
    legible=set()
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
        byte=lambda i: ctypes.c_uint8.from_address(ram+(i^1)).value
        scene=byte(0xf500)
        x=word(player)
        enemy=word(enemies)
        speaking=byte(talking)
        page=byte(dialog) if speaking else -1
        # Use the rendered window, not only the dialogue timer. The
        # opening palette bug displayed dark red in place of white.
        if scene in (22,36) and page in range(9):
            letters=pixels[:56,:208]
            if np.count_nonzero(((letters&0xf800)>=0xd000) &
                                ((letters&0x07e0)>=0x0680) & ((letters&31)>=26))>100:
                legible.add(page)
        rows.append((n,colors,x,word(player+2)+16,word(player+6),word(cam),byte(hp),
                     scene,word(camy),page,enemy,byte(enemies+8),byte(pan)))
        if n%100==0 or (page>=0 and len(rows)>6 and rows[-6][9]!=page and rows[-5][9]==page):
            gx.write_png(args.output/f'frame-{n}.png',image)
        if scene not in (22,36) or speaking or byte(pan):
            return
        dx=enemy-x
        if scene==22 or dx>26:
            keys.add((n+1,gx.BUTTONS['right']))
        elif dx<-26:
            keys.add((n+1,gx.BUTTONS['left']))
        if n%18==0:
            keys.add((n+1,gx.BUTTONS['a']))
    camy,enemies,dialog,talking,pan=map(address,('camera_y','enemies','dialog','talking','pan'))
    events=['600:start:4','2250:start:4']+[f'{2100+20*i}:left:4' for i in range(7)]
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    sys.argv=['late','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','15200' if args.exit else '3350','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene,camy,page,enemy,enemy_hp,pan')
    scenes=[r[7] for i,r in enumerate(rows) if not i or rows[i-1][7]!=r[7]]
    print("peak",max(r[1] for r in rows),"scenes",scenes)
    assert max(r[1] for r in rows)<=61
    assert rows[0][7]==22
    assert any(r[5]==256 for r in rows)
    if args.exit:
        assert scenes==[22,36,46,47,48,10]
        assert legible==set(range(9)),legible
        assert all(any(r[7]==22 and r[5]==x for r in rows) for x in range(0,3585,8))
        assert any(r[7]==36 and r[11]==12 and r[8]==288 for r in rows)
        assert any(r[7]==22 and r[2]>=3822 and r[3]==448 and r[6] for r in rows)
        assert any(r[7]==36 and r[8]==288 and r[6] and r[11]==0 for r in rows)
        for page in range(9):
            assert sum(r[9]==page and r[7] in (22,36) for r in rows)==(150 if args.pal else 180),page

if __name__=="__main__":
    main()
