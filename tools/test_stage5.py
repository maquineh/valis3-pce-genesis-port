"""Follow STG5A from the first shaft to the title without changing GX memory."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from test_tower import tower_route
from test_gallery import gallery_route


def opening_reference(kind,n):
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    e=capture((664,3,9,2))
    for i in range(24):write_work(e,0x23d9+i,0)
    for i in range(51):write_work(e,0x2a16+i,0)
    e.mem[0x103c3c]=0x60
    for addr,z in [(0xd0,kind),(0xd2,0),(0xd3,0x9a),(0xd6,0),(0xd7,0x2d),(0x21,128)]:
        write_work(e,0x2000+addr,z)
    e.cpu.x=9
    call(e,0x55a4)
    # Move the temporary spawn to the dedicated boss slot before summoning.
    for base in range(0x23d9,0x2a16,25):
        write_work(e,base+9,e.read(base+10))
    write_work(e,0x23d9+10,0)
    write_u16(e,0x2568,0x2581,(2304+92)*16)
    write_u16(e,0x2536,0x254f,0x2d00)
    for t in range(n):
        write_work(e,0x2709,80)
        write_work(e,0x22d0,t&255)
        call(e,0x584d)
        a=snapshot(e,9)
        orbs=[]
        for i in range(10,16):
            if e.read(0x23d9+i):
                b=snapshot(e,i)
                orbs.append(((b['x_pixels']-2304)*16,(b['y_pixels']-544)*16,b['current_frame']))
        yield (int(a['x_pixels']-2304), a['y_pixels']-544, a['current_frame']-100,
               bool(e.read(0x2a16+26)),orbs)


def check_opening(fight,orbit):
    samples={r[9]:r for r in reversed(fight) if r[7] and not r[6] and r[9]}

    for age,ref in enumerate(opening_reference(11,460),1):
        if age>=344:
            actual=orbit[age-344]
            visible=[p for p in ref[4] if -256<=p[1]<240*16 and -256<=p[0]<272*16]
            assert actual==visible,(age,actual,visible)
        if age>442:
            continue
        r=samples[age]
        actual=(r[3]+8-1280,r[4]+16,r[8],bool(r[11]))
        assert actual[:3]==ref[:3],(age,actual,ref)
        if age<=89:
            assert actual[3]==ref[3],(age,actual,ref)
    print('Glames grounded opening',442)
    start=next(i for i,r in enumerate(fight) if r[5]==25 and r[9]==0)
    for t,ref in enumerate(opening_reference(12,240),1):
        row=fight[start+t]
        actual=(row[3]-1272,row[4]+16,row[8])
        expected=(ref[0],int(ref[1]),ref[2])
        assert actual==expected,(t,actual,expected)
    print('Glames flight',240)


def check_glames_cast(kind,trace):
    """Replay each cast through $6140 and $62AD with the observed origin."""
    from probe_phase2 import capture
    from probe_castle_actors import call,write_u16,write_work
    e=capture((664,3,5,2))
    e.mem[0x103c3c]=0x60
    for i in range(51):
        write_work(e,0x2a16+i,0)
    x,y,_,shots=trace[0]
    write_u16(e,0x2870+9,0x2889+9,(x+8-1280)*16)
    write_u16(e,0x283e+9,0x2857+9,(y+48)*16)
    write_u16(e,0x29e6,0x29e7,0)
    write_u16(e,0x29e8,0x29e9,0)
    write_work(e,0x23f2+9,128 if shots[0][2]&32768 else 0)
    e.cpu.x=9
    e.cpu.a=22+kind
    call(e,0x6140)
    for t,(_,_,mask,shots) in enumerate(trace):
        for i in range(8):
            slot=26-i
            assert bool(mask&(1<<i))==bool(e.read(0x2a16+slot)),(kind,t,i,mask)
            if not mask&(1<<i):
                continue
            def coord(a):
                return e.read(a+slot)+256*e.read(a+slot+51)
            ref=(coord(0x2dac),coord(0x2e12)-512)
            assert shots[i][:2]==ref,(kind,t,i,shots[i],ref)
        call(e,0x62ad)
    print('Glames pattern',kind,len(trace))


def check_bars(rows):
    """Replay tower and gallery damage contacts in the resident $C2A7 routine."""
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16
    for scene,ids in ((26,(12,22,23,24,26,27,31,33)),(25,(38,39,40,41))):
        e=capture((664,0,0,8) if scene==26 else (664,1,5,0))
        for i in range(24):
            write_work(e,0x23d9+i,0)
        for i,k in enumerate(ids):
            e.cpu.x=9+i
            e.cpu.y=k
            call(e,0x56d2)
        e.mem[0x103c3c]=0x60
        call(e,0x584d)
        contacts=0
        for prev,row in zip(rows,rows[1:]):
            if prev[1]!=scene or row[1]!=scene or prev[5]-row[5]!=10:
                continue
            for addr in (0x2378,0x2398,0x23a0,0x24eb,0x2026):
                write_work(e,addr,0)
            write_work(e,0x238d,prev[5])
            write_u16(e,0x20c2,0x20c3,(row[2]+8+(1024 if scene==25 else 0))*16)
            write_u16(e,0x20c0,0x20c1,(row[3]-24)*16)
            write_work(e,0x20d4,3)
            write_work(e,0x20d5,22)
            call(e,0xc2a7)
            assert (e.read(0x238d),e.read(0x24eb))==(row[5],90),row
            contacts+=1
        assert contacts>0
        print('bar contacts',scene,contacts)


def check_drip_source(index,route):
    from probe_castle_actors import call,write_work,snapshot
    from probe_phase2 import capture
    e=capture((664,3,5,2))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=index
    call(e,0x56d2)
    e.mem[0x103c3c]=0x60
    for tick,state in enumerate(route):
        call(e,0x584d)
        actor=snapshot(e,9)
        ref_y=(actor['y_12_4_raw']-544*16)//8
        ref_frame=actor['current_frame']&127
        assert (state>>7,state&127)==(ref_y,ref_frame),(index,tick,state,ref_y,ref_frame)


def check_pit_source(index,route):
    """Drive the resident STG5A handler with the same player coordinates."""
    from probe_castle_actors import call,write_u16,write_work
    from probe_phase2 import capture
    e=capture((664,1,5,0))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=index
    call(e,0x56d2)
    e.mem[0x103c3c]=0x60  # silence BIOS audio in the isolated probe
    for tick,(x,y,speed,feet) in enumerate(route):
        write_u16(e,0x2568,0x2581,(x+1024)*16)
        write_u16(e,0x2536,0x254f,feet*16)
        call(e,0x584d)
        ref_y=e.read(0x2857+9)*16+e.read(0x283e+9)//16
        ref_speed=e.read(0x24a1+9)
        assert (y,speed&255)==(ref_y,ref_speed),(index,tick,y,speed,ref_y,ref_speed)


def check_stars(artifacts):
    import struct
    from pack_phase4 import ROOT,read_mode1_user_sectors
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),664,40)
    rooms=[[] for _ in range(4)]
    for i in range(60,92):
        x,y=block[0x980+i],block[0x924+i]
        r=(0 if x<16 else 2) if x<64 else (1 if y<32 else 3)
        left,top=[(0,0),(64,0),(32,0),(64,34)][r]
        rooms[r].append(struct.pack('>HBBBB' if r%2 else '>HHBBBx',
                                    (x-left)*16+8,(y-top)*16+8,block[0x9dc+i],0,1))
    assert list(map(len,rooms))==[12,5,8,7]
    for module,indices,size in [('tower',(0,2),12*8),('gallery',(1,3),7*6)]:
        data=b''.join(b''.join(rooms[i]).ljust(size,bytes(1)) for i in indices)
        assert data in (artifacts/f'build/{module}.mmd.elf').read_bytes()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--spells',action='store_true')
    parser.add_argument('--ending',action='store_true')
    parser.add_argument('--source',action='store_true')
    args=parser.parse_args()
    if args.ending:
        from test_story_frames import reference,digest
        from test_story_subtitles import subtitles,caption_top
        overlays={(t,a):(b,m,r) for t,a,b,m,r in subtitles() if 18<=t<=20}
        composites={t:{} for t in range(18,21)}
        refs={t:reference(t,overlays,composites[t]) for t in composites}
        refs[21]=reference(21)
        seen={t:set() for t in refs}
        bad=[]
        cues=list(c for c in subtitles() if c[0]>=18)
        started=set()
        captions=set()
        mismatches=set()
        sym=(args.artifacts/'build/player.mmd.elf.sym').read_text()
        timer=next(int(v[0],16)&65535 for l in sym.splitlines() if len(v:=l.split())==3 and v[2]=='elapsed')
    events=['600:start:4','2250:start:4']+[f'{2080+20*i}:left:4' for i in range(8)]
    routes=[(2450,tower_route()[0]),(4110,gallery_route(1,0)),
            # Enter the second tower with 1 HP, then retry after the guard hit.
            (5800,[v for v in tower_route(True)[0] if int(v.split(':')[0])<2570]),
            (6040,tower_route(True)[0]),(7440,gallery_route(3,0))]
    for start,route in routes:
        for event in route:
            frame,keys=event.split(':',1)
            events.append(f'{start+int(frame)-2450}:{keys}')
    addresses={}
    for module in ('tower','gallery'):
        symbols=(args.artifacts/f'build/{module}.mmd.elf.sym').read_text()
        addresses[module]={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
                           if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    events=[e for e in events if int(e.split(':')[0])<8060]
    events.append('8088:right:12')
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    stars={}
    fight=[]
    spells=set()
    active_shots={}
    overlap=[]
    orbit=[]
    volleys={}
    pages=set()
    ram=None
    rows=[]
    drips=[[],[],[]]
    pits=[[] for _ in range(3)]
    wall_samples={25:0,28:0}
    previous_wall=None
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,video):
        nonlocal previous_wall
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
        if scene in (26,25,27,28) and colors>10:
            if (scene==27 and hp==24 and rows[-2][1]==scene and rows[-2][5]==0
                    and rows[-2][-1]>10):
                gx.check_pickup_retry(ram,symbols,12,n)
            inv=symbols['campaign_items']+6
            stars[scene]=tuple(word(inv+2*i) for i in range(16,20))
        if scene==28 and 190<=word(player)<1300 and not ctypes.c_uint8.from_address(ram+(symbols['duel']^1)).value:
            for i,center in enumerate((360,1128,1176)):
                if abs(center-word(player)-8)>144:
                    continue
                state=word(symbols['drip_state']+2*i)
                drips[i].append(state)
                if len(drips[i])==124:
                    gx.write_png(args.output/f'drip-{i}.png',video)
        if scene==25 and 900<=word(player)<=3038:
            for i,center in enumerate((1048,1272,2824)):
                e=symbols['enemies']+12*(2+i)
                if word(e)+8!=center:
                    continue
                vel=ctypes.c_int8.from_address(ram+((symbols['lift_speed']+i)^1)).value
                if vel or pits[i] and pits[i][-1][2]:
                    pits[i].append((word(player)+8,word(e+2)+32,vel,word(player+2)+16))
                    if len(pits[i])==44:
                        gx.write_png(args.output/f'pit-{i}.png',video)
        if scene in wall_samples and 240<=word(player)<900:
            # Compare both halves of each brick course over two ticks.
            # A 4px pan must shift the wall by 2px, including between tiles.
            y=80 if scene==25 else 64
            wall=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))[y:y+32,8:88]
            if previous_wall is None or previous_wall[0]!=scene or n>previous_wall[1]+2:
                previous_wall=scene,n,word(player),wall.copy()
            elif n==previous_wall[1]+2:
                _,_,x,old=previous_wall
                previous_wall=None
                if word(player)==x+4:
                    errors=[(old[:,dx:dx+76]!=wall[:,:76]).reshape(4,-1).sum(1)
                            for dx in (0,2,4)]
                    if np.all(errors[1]<np.minimum(errors[0],errors[2])):
                        wall_samples[scene]+=1
        if 41<=scene<=44:
            if not args.ending:
                if n%24==0:
                    keys.add((n+1,gx.BUTTONS['start']))
                return
            track=scene-23
            pix=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
            active=pix if track==21 else pix[:192]
            key=digest(active)
            if key in refs[track] and (track==21 or digest(pix[192:]) in composites[track][key]):
                seen[track].add(key)
            elif seen[track] and np.any(pix):
                if len(bad)<4:
                    gx.write_png(args.output/f'bad-{track}-{n}.png',video)
                bad.append((track,n))
            if n%500==0:
                gx.write_png(args.output/f'ending-{track}-{n}.png',video)
            if seen[track] and n%5==0:
                t=(word(timer)*65536+word(timer+2))/3255-4
                # The BIOS changes the module ID before clearing the old clock.
                if t<1:
                    started.add(track)
                if track not in started:
                    return
                # The player clock stops on THE END. Use emulator frames for Start.
                if track==21 and n==(33000 if args.pal else 38000):
                    keys.add((n+1,gx.BUTTONS['start']))
                for k,a,b,mask,lines in cues:
                    if k==track and abs(t-(a+b)/2)<(b-a)/4:
                        top=caption_top(track,lines)
                        if np.array_equal((pix[192+top:]>>11)>=27,mask[top:]):
                            captions.add((k,a))
                        else:
                            if (k,a) not in mismatches:
                                print('caption issue',k,a,n,t,np.count_nonzero(mask),np.count_nonzero((pix[192+top:]>>11)>=27),flush=True)
                                gx.write_png(args.output/f'bad-caption-{k}-{n}.png',video)
                            mismatches.add((k,a))
            return
        if scene==28 and n>=8080:
            byte=lambda i:ctypes.c_uint8.from_address(ram+(i^1)).value
            e=symbols['enemies']
            page=byte(symbols['warning'])
            active=byte(symbols['duel'])
            pose=byte(symbols['boss_pose'])
            age=word(symbols['attack_age'])
            latest=byte(symbols['latest'])
            banks=[symbols['volleys']+66*i for i in range(4)]
            masks=[byte(base+64) for base in banks]
            fight.append((n,word(player),hp,word(e),word(e+2),byte(e+8),page,active,pose,age,
                          byte(symbols['spell']),masks[latest]))
            if page and page not in pages:
                gx.write_png(args.output/f'page-{page}.png',video)
                pages.add(page)
            if active and not page and byte(e+8):
                if args.source and args.spells and byte(symbols['orbit_mask']):
                    orbit.append([(ctypes.c_int16(word(symbols['orbs']+8*i)).value,
                                   word(symbols['orbs']+8*i+2),
                                   117+int(byte(symbols['orb_frame']+i)>=2))
                                  for i in range(6) if byte(symbols['orbit_mask'])&(1<<i)])
                if n%12==0:
                    gx.write_png(args.output/f'duel-{n}.png',video)
                ground=byte(symbols['opening'])
                wait=args.spells and age<(460 if ground else 60)
                delta=word(e)-word(player)
                if wait and not ground and age<32:
                    keys.add((n+1,gx.BUTTONS['left']))
                elif (wait and ground and word(player)<1364) or (not wait and delta>26):
                    keys.add((n+1,gx.BUTTONS['right']))
                elif not wait and delta< -15:
                    keys.add((n+1,gx.BUTTONS['left']))
                if sum(bool(m) for m in masks)>1:
                    overlap.append(n)
                for bank,(base,mask) in enumerate(zip(banks,masks)):
                    if not mask:
                        active_shots.pop(bank,None)
                        continue
                    kind=byte(base+65)
                    spells.add(kind)
                    if args.source:
                        if bank not in active_shots:
                            path=[]
                            volleys.setdefault(kind,[]).append(path)
                            active_shots[bank]=path
                        parts=[tuple(word(base+8*i+j) for j in (0,2,4)) for i in range(8)]
                        active_shots[bank].append((fight[-2][3],fight[-2][4],mask,parts))
                if not wait and not ground and word(e+2)<165 and age%38==1:
                    keys.update((n+i,gx.BUTTONS['b']) for i in range(1,13))
                if not wait and (n%19==0 if ground else (age-60)%18==0):
                    keys.add((n+1,gx.BUTTONS['a']))
            elif not active:
                keys.add((n+1,gx.BUTTONS['right']))
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['stage5','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',('37000' if args.pal else '41000') if args.ending else '12400','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    if args.source:
        check_stars(args.artifacts)
    # The retry in tower two must preserve both earlier rooms.
    assert stars[26]==(0,0xa65,0,0) and stars[25]==(0x1b,0xa65,0,0), stars
    assert stars[27][:2]==stars[25][:2] and stars[28]==(*stars[27][:3],0x27), stars
    print('Stars',stars)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    np.savetxt(args.output/'fight.csv',fight,fmt='%d',delimiter=',',
               header='frame,x,hp,boss_x,boss_y,boss_hp,page,active,pose,age,spell,shot')
    print('pages',pages,'magic',spells)
    print('ceiling drops',list(map(len,drips)))
    if args.source:
        if args.spells:
            check_opening(fight,orbit)
            assert set(volleys)=={0,1,2}
            print('Overlapping casts',len(overlap))
            assert overlap
            for k,paths in volleys.items():
                for trace in paths:
                    check_glames_cast(k,trace)
        check_bars(rows)
        packed=np.fromfile(Path(__file__).resolve().parents[1]/'game/res/gfx/gallery3.bin','>u2')[-448:]
    for index,route in zip((56,58,59),drips):
        assert len(route)>=120 and any(v&127==94 for v in route)
        if args.source:
            cycle=packed[:211] if index==56 else packed[211:]
            # In a running traversal the player leaves before the second splash.
            # Check the live prefix, then replay two full packed cycles in the PCE.
            expected=np.roll(cycle,-1).tolist()*2
            assert route==expected[:len(route)]
            check_drip_source(index,expected)
    for index,center,pit in zip((35,36,42),(1048,1272,2824),pits):
        assert pit and pit[0][:3]==(center-32,304,-64)
        assert any(v[2]==24 for v in pit)
        if index!=42:
            assert pit[-1][1:3]==(304,0)
        if args.source:
            check_pit_source(index,pit)
        print('pit',len(pit),pit[:1],min(pit,key=lambda v:v[1],default=None),pit[-1:])
    print('half-speed brick courses',wall_samples)
    assert min(wall_samples.values())>=30
    assert pages=={1,2,3,4}
    assert any(r[2]==24 and r[5]==20 and r[6]==1 for r in fight)
    assert any(r[5]==0 and r[6]==4 and r[2]>0 for r in fight)
    if args.spells:
        assert spells=={0,1,2}
        hits={(b[10],a[2]-b[2]) for a,b in zip(fight,fight[1:]) if b[11] and a[2]>b[2]}
        assert {(0,4),(1,3),(2,2)}<=hits,hits
        assert set(range(14))<={r[8] for r in fight}
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print(changes,'peak',max(r[-1] for r in rows))
    if args.ending:
        print('ending',[(k,len(seen[k]),len(refs[k])) for k in refs],len(bad),bad[:4])
        print('captions',len(captions),mismatches)
        print('missing',[(t,r[k]) for t,r in refs.items() for k in r.keys()-seen[t]][:15])
        assert not bad and all(len(seen[k])==len(refs[k]) for k in refs)
        assert len(captions)==len(cues) and not mismatches
    assert [c for _,c in changes]==[26,25,27,28,41]+([42,43,44] if args.ending else [])+[1]
    # A game over also returns to the title. Require a live player at
    # the actual exit of each room before accepting the module change.
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    for row,minimum,feet in zip(departure,(80,3038,80,1280),(112,128,112,176)):
        assert row[2]>=minimum and row[3]==feet and row[4] and 0<row[5]<=24,row
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
