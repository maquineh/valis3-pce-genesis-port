"""Drive the five STG3A and STG3B rooms with pad input, checking exits and color use."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx


def route(name):
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx'/f'castle{name}.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    offset=136+384*32+56*(width//8+width//16+16)
    floor=data[offset:offset+width//8]
    from corridor_route import plan
    return plan(width,floor,name,40 if name==2 else 120,16)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    args = parser.parse_args()
    from test_story_frames import ActPlayback
    movie=ActPlayback(args.artifacts,14,15,16)
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(5)]
    start=2450
    widths=[]
    jumps_at={}
    for name in range(3):
        width,jumps,length=route(name)
        widths.append(width)
        if name==2:
            # The flooded gate uses feedback from the player and bell below.
            break
        events.append(f'{start}:right:{length+30}')
        jumps_at[start]=(length,{120+2*i:hold for i,hold in jumps})
        events.extend(f'{start+i}:a:2' for i in range(0,length,18))
        start+=length+180
    # Index long input scripts once instead of scanning every interval per button.
    pressed=set()
    for entry in events:
        frame,button,duration=gx.button_event(entry)
        pressed.update((n,button) for n in range(frame,frame+duration))
    gx.event_pressed=lambda events,n,key:(n,key) in pressed
    addresses={}
    for module in ('stage3a','stage3b'):
        symbols=(args.artifacts/f'build/{module}.mmd.elf.sym').read_text()
        addresses[module]={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
                           if len(v:=line.split())==3 and v[1] in ('b','B')}
    ram=None
    rows=[]
    seen=set()
    pages=set()
    bells=[]
    trial_hp=[]
    rotation={}
    volley=[]
    # CD sound requests can stall one or more frames. Time the jump
    # against observed X, never write to emulated RAM.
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
        movie.check(scene,n,video,ram)
        symbols=addresses['stage3b' if scene in (22,36) else 'stage3a']
        player=symbols['stage_player']
        word=lambda i:ctypes.c_uint16.from_address(ram+i).value
        hp=ctypes.c_uint8.from_address(ram+(symbols['stage_combat']^1)).value
        rows.append((n,scene,word(player),word(player+2)+16,word(player+6),hp,colors))
        for first,(length,buttons) in jumps_at.items():
            if first<=n+1<first+length+30 and word(player+6):
                hold=buttons.pop(word(player),0)
                pressed.update((n+1+i,gx.BUTTONS['b']) for i in range(hold))
        def byte(index):
            return ctypes.c_uint8.from_address(ram+(index^1)).value
        if scene==35 and word(symbols['room'])==2:
            phase=byte(symbols['bell_phase'])
            delay=byte(symbols['bell_delay'])
            pose=byte(symbols['bell_pose'])
            if phase>3:
                return
            bells.append((phase,delay,pose,byte(symbols['bell_damage'])))
            if delay==70:
                pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
                assert np.count_nonzero((pixels[8:16]>>11)>=27)>200
            if delay in (86,70,45) or len(bells)==40:
                gx.write_png(args.output/f'bell-{phase}-{delay}.png',video)
            if word(player)<160 or phase==3:
                pressed.add((n+1,gx.BUTTONS['right']))
            elif not delay:
                if word(player+6):
                    pressed.update((n+i,gx.BUTTONS['b']) for i in range(1,25))
                if word(player+2)<=80 and byte(symbols['stage_combat']+2)<=1:
                    pressed.add((n+1,gx.BUTTONS['a']))
        if scene in (5,34,35):
            for i in range(2):
                if byte(symbols['enemies']+i*12+9):
                    key=(byte(symbols['kind']+i),byte(symbols['pose']+i))
                    if key not in seen:
                        seen.add(key)
                        gx.write_png(args.output/f'enemy-{key[0]}-{key[1]}.png',video)
        if scene in (22,36) and n>=start:
            if byte(symbols['talking']):
                page=byte(symbols['dialog'])
                if page not in pages:
                    pages.add(page)
                    gx.write_png(args.output/f'dialog-{page}.png',video)
            elif not byte(symbols['pan']):
                if scene==36 and byte(symbols['trial']) and word(symbols['camera_y'])==288:
                    age=byte(symbols['tick'])
                    if 1<=age<=39 and age not in rotation:
                        rotation[age]=byte(symbols['pose'])
                        gx.write_png(args.output/f'mirror-{age}.png',video)
                    if age==39:
                        volley.append([word(symbols['bolts']+8*i+4) for i in range(3)])
                    if len(rotation)<39:
                        return
                dx=word(symbols['enemies'])-word(player)
                if scene==22 or dx>26:
                    pressed.add((n+1,gx.BUTTONS['right']))
                elif dx<-26:
                    pressed.add((n+1,gx.BUTTONS['left']))
                if n%18==0:
                    pressed.add((n+1,gx.BUTTONS['a']))
                if scene==36 and byte(symbols['trial']) and word(symbols['camera_y'])==288:
                    trial_hp.append(byte(symbols['enemies']+8))
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['castle','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(start+(12600 if args.pal else 13900)),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print('bells',len(bells),sorted(set(bells))[:10],bells[-2:])
    assert all(sum(p==j and d>0 for p,d,_,_ in bells)==90 for j in (1,2,3))
    assert set(q[2] for q in bells)==set(range(8))
    movie.finish()
    print(changes,'peak',max(r[-1] for r in rows))
    assert [c for _,c in changes]==[5,34,35,22,36,46,47,48,10]
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    for row,width in zip(departure,widths):
        assert row[2]>=width-18 and row[4] and 0<row[5]<=24,row
    assert pages==set(range(9)),pages
    cycle=[0]*3+[2]*2+[3]*2+[4]*2+[5]*2+[6]*2+[7]*3+[8]*2+[9]*2+[4]*2+[10]*2+[11]*2
    assert list(rotation.values())==cycle+[0,0,1,1]*3+[0],rotation
    assert volley and all(volley[0]),volley
    assert 12 in trial_hp and trial_hp[-1]==0,trial_hp[-8:]
    assert departure[3][2]>=3822 and departure[3][3]==448
    assert departure[4][5]>0
    print(sorted(seen))
    assert all((kind,pose) in seen for kind,count in enumerate([5,3,3]) for pose in range(count))
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
