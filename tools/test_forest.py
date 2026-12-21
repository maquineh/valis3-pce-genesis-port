"""Drive the whole forest and lake through the passenger menu into STG2C."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from corridor_route import plan


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--cham',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--keep',action='store_true')
    args=parser.parse_args()
    path=[]
    pages=set()
    motion=[]
    if args.keep:
        from keep_route import route
        path=route()
        symbols=(args.artifacts/'build/stage2c.mmd.elf.sym').read_text()
        keep={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
              if len(v:=line.split())==3 and v[1] in ('b','B')}
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx/forest.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    _,jumps,_=plan(width,data[-(width//8):],'forest')
    buttons={32+2*i:hold for i,hold in jumps}
    sym=(args.artifacts/'build/stage2b.mmd.elf.sym').read_text()
    addr={v[2]:int(v[0],16)&65535 for line in sym.splitlines()
          if len(v:=line.split())==3 and v[1] in ('b','B')}
    ram=None
    rows=[]
    seen=set()
    if args.resume:
        events+=['4700:start:4','5040:down:4','5060:start:4']
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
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
        byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
        word=lambda a:ctypes.c_uint16.from_address(ram+a).value
        scene=byte(0xf500)
        if args.keep and scene in (6,39,8,40,9):
            player=keep['stage_player']
            x=word(player)
            feet=word(player+2)+16
            page=byte(keep['script'])
            hp=byte(keep['stage_combat'])
            rows.append((n,scene,x,feet,hp,page,len(path),byte(keep['cham']),colors))
            if colors<=1 or n<5950:
                return
            if n%120==0 or page and page not in pages:
                gx.write_png(args.output/f'keep-{n}.png',video)
            if page:
                pages.add(page)
                return
            if scene in (6,39) and path and path[0][0]==(x,feet) and word(player+6):
                _,dx,hold,duration=path.pop(0)
                motion[:]=[dx,hold,duration]
            elif motion and rows[-2][2:4]!=(x,feet):
                motion[1]-=1
                motion[2]-=1
                if not motion[2]:
                    motion.clear()
            if motion and scene in (6,39):
                dx,hold,_=motion
                if dx:
                    keys.add((n+1,gx.BUTTONS['right' if dx>0 else 'left']))
                if hold>0:
                    keys.add((n+1,gx.BUTTONS['b']))
            if scene in (8,40):
                keys.add((n+1,gx.BUTTONS['right']))
            if n%18==0:
                keys.add((n+1,gx.BUTTONS['a']))
            return
        if args.keep and scene==20:
            if n%20==0:
                keys.add((n+1,gx.BUTTONS['a']))
            if n%100==0:
                gx.write_png(args.output/f'boss-{n}.png',video)
        player=addr['stage_player']
        x=word(player)
        hp=byte(addr['stage_combat'])
        page=byte(addr['boarding'])
        boat=word(addr['boat'])
        cham=byte(addr['cham'])
        rows.append((n,scene,x,word(player+2)+16,hp,page,boat,cham,colors))
        if n%150==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
        if scene==4 and x<3040:
            keys.add((n+1,gx.BUTTONS['right']))
            if word(player+6):
                hold=buttons.pop(x,0)
                keys.update((n+1+i,gx.BUTTONS['b']) for i in range(hold))
            if n%18==0:
                keys.add((n+1,gx.BUTTONS['a']))
        if scene in (37,38) and 1<=page<=4 and colors>1:
            if n%35==0:
                gx.write_png(args.output/f'page-{page}-{byte(addr["choice"])}.png',video)
                seen.add(page)
                key='right' if page==4 and args.cham and not byte(addr['choice']) else 'a'
                keys.add((n+1,gx.BUTTONS[key]))
        elif scene in (37,38) and colors>1 and boat>=32 and n%18==0:
            keys.add((n+1,gx.BUTTONS['a']))
    sys.argv=['forest','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','12600' if args.keep else '6400','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,scene,x,feet,hp,page,boat,cham,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print(changes,'peak',max(r[-1] for r in rows),'pages',seen)
    if args.keep:
        print('remaining',path[:2],pages)
        assert not path and pages=={1,2,3,5 if args.cham else 4,6,7}
        assert [c for _,c in changes]==[4,37,39 if args.cham else 6,40 if args.cham else 8,9,20,5]
    elif args.resume:
        assert [c for _,c in changes]==[4,37,1,38 if args.cham else 37,39 if args.cham else 6]
        before=rows[changes[2][0]-2451]
        restored=next(r for r in rows if r[0]>changes[3][0] and r[3]==160 and not r[5] and r[1] in (37,38))
        assert abs(restored[6]-before[6])<=2 and before[4]==restored[4] and restored[7]==args.cham
    else:
        assert [c for _,c in changes]==[4,37,39 if args.cham else 6]
    assert seen=={1,2,3,4}
    assert any(r[1]==4 and r[2]>=3038 and r[4] for r in rows)
    assert any(r[1] in (37,38) and r[6]>=2510 and r[7]==args.cham and r[4] for r in rows)
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
