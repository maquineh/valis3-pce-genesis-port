"""Run the STG5A galleries and verify the exits."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def gallery_route(room,initial_delay=2):
    events=[]
    if room==1:
        events.append('2450:right:1530')
        # Clear the first hanging bar before entering the chain of gaps.
        events.append(f'{2450+1185+initial_delay}:b:16')
        for i in (8,43,51,58,64,71,78,94,104,114,124,157,161,166,170,175,179):
            events.append(f'{2450+(16*i-48)//2+(initial_delay if i!=8 else 0)}:b:{6 if i in (157,166,175) else 11}')
    else:
        events+=['2450:right:648','3440:right:120']
        events += [f'{t}:b:6' for t in (2534,2568,2600)]
    events += [f'{n}:a:2' for n in range(2450,3960 if room==1 else 3440,19)]
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument("--room", type=int, choices=(1,3), default=1)

    parser.add_argument("--resume",action="store_true")
    parser.add_argument('--knight',action='store_true')
    parser.add_argument('--defense',action='store_true')
    args=parser.parse_args()
    if args.defense: args.knight=True
    chase=[]
    symbols=(args.artifacts/'build/gallery.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_x','stage_combat'))
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    pages=set()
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
        byte=lambda key:ctypes.c_uint8.from_address(ram+(address(key)^1)).value
        if args.knight and n<2850:
            if byte('knight_age'):
                chase.append((word(player)+8,word(address('tick')),word(address('enemies')+4),byte('knight_frame')))
                if args.defense and len(chase)==2:
                    keys.add((n+1,gx.BUTTONS['a']))
                if len(chase) in (2,45,123,131):
                    gx.write_png(args.output/f'guard-{len(chase)}.png',image)
        if args.room==3 and not args.resume and n>=3090 and rows[-1][-1]==28:
            page=ctypes.c_uint8.from_address(ram+(address('warning')^1)).value
            if page:
                pages.add(page)
            else:
                e=address('enemies')
                if word(player)<1300 or word(e)>word(player)+26:
                    keys.add((n+1,gx.BUTTONS['right']))
                elif word(e)<word(player)-15 and byte('duel'):
                    keys.add((n+1,gx.BUTTONS['left']))
                if byte('duel') and not byte('opening') and word(e+2)<165 and word(address('attack_age'))%38==1:
                    keys.update((n+i,gx.BUTTONS['b']) for i in range(1,13))
            if n%19==0:
                keys.add((n+1,gx.BUTTONS['a']))
        if rows[-1][-1]==41 and n%24==0:
            keys.add((n+1,gx.BUTTONS['start']))
        if n%100==0 or n==2450:
            gx.write_png(args.output/f'frame-{n}.png',image)
    events=['600:start:4','2250:start:4']
    events += [f'{2060+18*i}:left:4' for i in range(4 if args.room==1 else 9)]
    if args.knight:
        events+=['2450:right:228','2490:b:11']
    else:
        events+=gallery_route(args.room)
    if args.room==3 and not args.resume:
        events=[e for e in events if int(e.split(':')[0])<3090]
    if args.resume:
        # Start advances Nizetti's dialogue at x=1300. Stop walking
        # before the trigger so Start actually saves the gallery.
        pause=3020 if args.room==3 else 3110
        events=[e for e in events if int(e.split(':')[0])<pause]
        events=[f'2450:right:{pause-2450}' if e.startswith('2450:right:') else e for e in events]
        events+=['3140:start:4','3480:down:4','3500:start:4']
    sys.argv=['gallery','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','4150' if args.room==1 else '5200','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene')
    print("peak",max(r[1] for r in rows),"scenes",sorted({r[-1] for r in rows}))
    assert max(r[1] for r in rows)<=61
    assert rows[0][-1]==(25 if args.room==1 else 28)
    if args.resume:
        saved=rows[3139-2450]
        print('saved',saved,'loaded',rows[3750-2450])
        assert 1 in {r[-1] for r in rows}
        assert rows[3750-2450][2:]==saved[2:] and saved[2]>800
        return
    if args.knight:
        from probe_castle_actors import call,write_u16,write_work,snapshot
        from probe_phase2 import capture
        e=capture((664,1,5,0))
        for i in range(24):
            write_work(e,0x23d9+i,0)
        e.cpu.x=9
        e.cpu.y=34
        call(e,0x56d2)
        e.mem[0x103c3c]=0x60
        assert len(chase)>=160,len(chase)
        for n,(x,t,cx,pose) in enumerate(chase):
            write_work(e,0x22d0,t&255)
            write_work(e,0x2022,2 if args.defense and 3<=n<10 else 0)
            write_u16(e,0x2568,0x2581,(x+1024)*16)
            write_u16(e,0x2536,0x254f,176*16)
            call(e,0x584d)
            state=snapshot(e,9)
            ref=(state['x_12_4_raw']//8-2048,state['current_frame'])
            assert (cx,pose)==ref,(n,cx,pose,ref)
        if args.defense:
            assert sum(v[3]==46 for v in chase)==4
            assert sum(v[3]==47 for v in chase)==64
        print('guard pursuit and attack',len(chase))
        return
    assert max(r[5] for r in rows if r[-1]==rows[0][-1])==(2816 if args.room==1 else 1280)
    if args.room==3:
        assert pages=={1,2,3,4},pages
    assert rows[-1][-1]==(27 if args.room==1 else 1)


if __name__=="__main__":
    main()
