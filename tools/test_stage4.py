"""Drive the eight phase 4 rooms with pad input, checking exits and color use."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx


def route(name):
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx'/f'phase4{name}.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    offset=136+640*32+56*(width//8+width//16+16)
    floor=data[offset:offset+width//8]
    from corridor_route import plan
    return plan(width,floor,name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    args = parser.parse_args()
    from test_story_frames import ActPlayback
    movie=ActPlayback(args.artifacts,17)
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(8)]
    start=2450
    widths=[]
    jumps_at={}
    for name in 'a0 a1 b0 b1 b2 c0 c1 c2'.split():
        width,jumps,length=route(name)
        widths.append(width)
        events.append(f'{start}:right:{length+30}')
        jumps_at[start]=(length,{32+2*i:hold for i,hold in jumps})
        events.extend(f'{start+i}:a:2' for i in range(0,length,11)
                      if name!="b0" or not 110<=i<=245)
        start+=length+180
    # Index long input scripts once instead of scanning every interval per button.
    pressed=set()
    for entry in events:
        frame,button,duration=gx.button_event(entry)
        pressed.update((n,button) for n in range(frame,frame+duration))
    gx.event_pressed=lambda events,n,key:(n,key) in pressed
    addresses={}
    for module in ('stage4a',):
        symbols=(args.artifacts/f'build/{module}.mmd.elf.sym').read_text()
        addresses[module]={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
                           if len(v:=line.split())==3 and v[1] in ('b','B')}
    ram=None
    rows=[]
    seen=set()
    duel=[]
    pages=set()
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
        symbols=addresses['stage4a']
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
        sector=word(symbols['sector'])
        if scene in (23,30,31,24,32,33) and sector in (584,624):
            enemies=symbols['stage_enemies']
            if scene==33 and byte(symbols['ice_active']):
                pose=byte(symbols['ice_pose'])
                tick=word(symbols['ice_tick'])
                life=byte(enemies+12+8)
                shot=byte(symbols['column_shots']+6)
                if not any(entry[1]==pose for entry in duel) or tick in (103,176):
                    gx.write_png(args.output/f'ice-{pose}-{tick}.png',video)
                duel.append((tick,pose,life,shot))
                page=byte(symbols['ice_page'])
                if page and page not in pages:
                    pages.add(page)
                    gx.write_png(args.output/f'ashura-{page}.png',video)
                if not life and byte(symbols['ice_clear'])==24:
                    gx.write_png(args.output/'fallen.png',video)
                pressed.discard((n+1,gx.BUTTONS['right']))
                pressed.discard((n+1,gx.BUTTONS['a']))
                if len(duel)>255 and life:
                    if word(player)<widths[-1]-116:
                        pressed.add((n+1,gx.BUTTONS['right']))
                    if n%11==0:
                        pressed.add((n+1,gx.BUTTONS['a']))
                return
            visible=[]
            if byte(enemies+9) and byte(symbols['skull_motion']+8):
                visible.append(('small',byte(symbols['small_pose'])))
            if byte(enemies+12+9):
                visible.append(('large',byte(symbols['large_pose'])))
            if byte(symbols['column_shots']+6):
                visible.append(('shot',0))
            for kind,pose in visible:
                key=(sector,kind,pose)
                if key not in seen:
                    seen.add(key)
                    gx.write_png(args.output/f'{sector}-{kind}-{pose}.png',video)
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['stage4','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(start+6100),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    movie.finish()
    print(changes,'peak',max(r[-1] for r in rows))
    assert [c for _,c in changes]==[10,29,23,30,31,24,32,33,49,26]
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    print('duel',len(duel),sorted(set(q[2] for q in duel)),sorted(set(q[1] for q in duel)))
    assert duel[0][2]==36 and duel[-1][2]==0
    assert set(q[1] for q in duel)==set(range(13))
    assert all(any(a<=tick<=b and shot for tick,_,_,shot in duel) for a,b in [(97,120),(170,190)])
    assert pages==set(range(1,7)),pages
    assert widths[-1]-256<=departure[-2][2]<widths[-1] and departure[-2][4]
    assert 0<departure[-2][5]<=24
    for row,width in zip(departure[:-2],widths[:-1],strict=True):
        assert row[2]>=width-34 and row[4] and 0<row[5]<=24,row
    print(sorted(seen))
    for sector,count in ((584,6),(624,2)):
        assert all((sector,'small',i) in seen for i in range(3))
        assert all((sector,'large',i) in seen for i in range(count))
    assert (624,'shot',0) in seen
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
