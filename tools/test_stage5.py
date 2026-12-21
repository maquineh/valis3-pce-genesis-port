"""Follow STG5A from the first shaft to the title without changing GX memory."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from test_tower import tower_route
from test_gallery import gallery_route


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    args=parser.parse_args()
    events=['600:start:4','2250:start:4']+[f'{2080+20*i}:left:4' for i in range(8)]
    routes=[(2450,tower_route()[0]),(4110,gallery_route(1,0)),
            (5800,tower_route(True,False,0)[0]),(7200,gallery_route(3,0))]
    for start,route in routes:
        for event in route:
            frame,keys=event.split(':',1)
            events.append(f'{start+int(frame)-2450}:{keys}')
    addresses={}
    for module in ('tower','gallery'):
        symbols=(args.artifacts/f'build/{module}.mmd.elf.sym').read_text()
        addresses[module]={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
                           if len(v:=line.split())==3 and v[1] in ('b','B')}
    ram=None
    rows=[]
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,video):
        if n<2450:
            return
        w,h,pitch,fmt,raw=video
        assert fmt==2
        colors=np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel()))
        scene=ctypes.c_uint8.from_address(ram+0xf501).value
        symbols=addresses['tower' if scene in (26,27) else 'gallery']
        player=symbols['stage_player']
        word=lambda i:ctypes.c_uint16.from_address(ram+i).value
        hp=ctypes.c_uint8.from_address(ram+(symbols['stage_combat']^1)).value
        rows.append((n,scene,word(player),word(player+2)+16,word(player+6),hp,colors))
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['stage5','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','8540','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print(changes,'peak',max(r[-1] for r in rows))
    assert [c for _,c in changes]==[26,25,27,28,1]
    # A game over also returns to the title. Require a live player at
    # the actual exit of each room before accepting the module change.
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    for row,minimum,feet in zip(departure,(80,3038,80,1500),(112,128,112,176)):
        assert row[2]>=minimum and row[3]==feet and row[4] and 0<row[5]<=24,row
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
