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
    parser.add_argument('--spells',action='store_true')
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
    events=[e for e in events if int(e.split(':')[0])<7820]
    events.append('7848:right:12')
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    fight=[]
    spells=set()
    pages=set()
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
        if scene==28 and n>=7840:
            byte=lambda i:ctypes.c_uint8.from_address(ram+(i^1)).value
            e=symbols['enemies']
            page=byte(symbols['warning'])
            active=byte(symbols['duel'])
            pose=byte(symbols['boss_pose'])
            age=word(symbols['attack_age'])
            fight.append((n,word(player),hp,word(e),word(e+2),byte(e+8),page,active,pose,age,
                          byte(symbols['spell']),word(symbols['shot_v'])))
            if page and page not in pages:
                gx.write_png(args.output/f'page-{page}.png',video)
                pages.add(page)
            if active and not page:
                if n%12==0:
                    gx.write_png(args.output/f'duel-{n}.png',video)
                if word(e)-word(player)>26:
                    keys.add((n+1,gx.BUTTONS['right']))
                if word(symbols['shot_v']):
                    spells.add(byte(symbols['spell']))
                if args.spells and age==153 and byte(symbols['spell'])==0:
                    keys.update((n+i,gx.BUTTONS['b']) for i in range(1,17))
                if n%19==0 and (not args.spells or len(spells)==3):
                    keys.add((n+1,gx.BUTTONS['a']))
            elif not active:
                keys.add((n+1,gx.BUTTONS['right']))
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['stage5','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','10400','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    np.savetxt(args.output/'fight.csv',fight,fmt='%d',delimiter=',',
               header='frame,x,hp,boss_x,boss_y,boss_hp,page,active,pose,age,spell,shot')
    print('pages',pages,'magic',spells)
    assert pages=={1,2,3,4}
    assert any(r[5]==20 and r[6]==1 for r in fight)
    assert any(r[5]==0 and r[6]==4 and r[2]>0 for r in fight)
    if args.spells:
        assert spells=={0,1,2}
        assert set(range(14))<={r[8] for r in fight}
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print(changes,'peak',max(r[-1] for r in rows))
    assert [c for _,c in changes]==[26,25,27,28,1]
    # A game over also returns to the title. Require a live player at
    # the actual exit of each room before accepting the module change.
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    for row,minimum,feet in zip(departure,(80,3038,80,1280),(112,128,112,176)):
        assert row[2]>=minimum and row[3]==feet and row[4] and 0<row[5]<=24,row
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
