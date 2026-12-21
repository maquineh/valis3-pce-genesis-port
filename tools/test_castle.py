"""Drive the five STG3A and STG3B rooms with pad input, checking exits and color use."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx


from castle_route import plan


def check_pursuit(path):
    from probe_phase3b import sample_at
    from probe_castle_actors import call,write_work,write_u16,snapshot
    # Supply only the observed camera and player path. The PCE chooses
    # the spawn height before testing the 360-update cooldown.
    heights=[]
    checked=spawns=0
    poses=set()
    for n,px,py,x,y,fx,fy,pose,waiting,delay,flash,face,cx,cy,seed in path:
        if delay==360:
            spawns+=1
            if spawns==1:
                e=sample_at(cx//256,cy//16+8)
            else:
                for _ in range(359):
                    e.cpu.a=6
                    call(e,0x9dd2)
            write_u16(e,0x29e6,0x29e7,cx*16)
            write_u16(e,0x29e8,0x29e9,cy*16)
            for i in range(24):
                write_work(e,0x23d9+i,0)
            e.mem[0x103c3c]=0x60
            for addr in (0x2021,0x303b,0x303c):
                write_work(e,addr,0)
            call(e,0x7307)
            assert e.read(0x303b)+256*e.read(0x303c)==360
            assert snapshot(e,10)['object_type']==1
            assert seed==e.read(0x22d2)+256*e.read(0x22d3),(n,seed)
            a=snapshot(e,10)
            assert (x,y)==(a['x_pixels'],a['y_pixels']),(n,x,y,a)
            heights.append(y-(cy&~15))
            prev=361
        if delay==prev or flash:
            continue
        prev=delay
        write_u16(e,0x2568,0x2581,px*16)
        write_u16(e,0x2536,0x254f,py*16)
        call(e,0x584d)
        a=snapshot(e,10)
        expected=(a['x_12_4_raw'],a['y_12_4_raw'],a['current_frame'])
        actual=(16*x+fx,16*y+fy,255 if waiting else pose+41)
        assert actual==expected,(n,delay,actual,expected)
        if not waiting and abs(x-px)<140:
            assert face==pose,(n,x,px,pose,face)
            poses.add(face)
            checked+=1
    assert spawns==4 and checked>=450 and poses==set(range(12))-{1}
    print('Pursuit',checked,sorted(poses),'heights',heights)


def check_road_arcs(block,arcs):
    """Replay the opening jumps of each sentry with the observed player X."""
    from probe_phase3b import sample_at
    from probe_castle_actors import call,write_work,write_u16,snapshot
    for record,path in enumerate(arcs,13):
        x=block[0x980+record]*16+8
        y=block[0x924+record]+1
        e=sample_at(x//256,y)
        for j in range(24):
            write_work(e,0x23d9+j,0)
        e.mem[0x103c3c]=0x60
        e.cpu.x=9
        e.cpu.y=record
        call(e,0x56d2)
        offset=None
        landings=[]
        for t,(px,sx,sy,frame) in enumerate(path):
            write_u16(e,0x2568,0x2581,px*16)
            write_u16(e,0x2536,0x254f,y*256)
            write_work(e,0x22d0,t&255)
            call(e,0x584d)
            a=snapshot(e,9)
            if a['current_frame']==55 and offset is None:
                offset=int(a['y_pixels']*2)-sy
                assert offset in (-1,0),(record,t,offset)
            expected=(a['x_pixels'],a['current_frame'])
            assert (sx,frame)==expected,(record,t,sx,frame,expected)
            if frame==54 and t and path[t-1][3]==57:
                landings.append((t,sx))
                if len(landings)==(3 if record==13 else 1):
                    break
            assert sy+(offset or 0)==int(a['y_pixels']*2),(record,t,sy,offset,a['y_pixels'])
        else:
            raise AssertionError((record,len(path),'missing landing'))
        if record==13:
            assert landings==[(94,720),(154,780),(243,838)],landings
        print('Guard',record,'landings',landings,'floor adjustment',offset/2)


def check_castle_stars(artifacts):
    import struct
    from pack_phase4 import ROOT,read_mode1_user_sectors
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),464,40)
    stars=[]
    for i in range(60,92):
        room,row=divmod(block[0x924+i],16)
        x=block[0x980+i]*16+8
        stars.append(struct.pack('>HBBBB',x,row*16-24,block[0x9dc+i],room,1))
    assert b''.join(stars) in (artifacts/'build/stage3a.mmd.elf').read_bytes()
    print('Castle star records',len(stars))


def trial_reference():
    from probe_phase3b import sample_at
    from probe_castle_actors import call,write_work,write_u16,snapshot
    e=sample_at(14,26)
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    for addr in (0x2021,0x3041,0x2f2f):
        write_work(e,addr,0)
    for i in range(180):
        call(e,0x736c)
        assert bool(e.read(0x23d9+10)&128)==(i==179)
    origin=snapshot(e,10)
    assert origin['object_type']==2
    positions=[]
    for i in range(326):
        px=128 if not i else max(8,128-2*i)
        write_u16(e,0x2568,0x2581,(3584+px)*16)
        write_u16(e,0x2536,0x254f,448*16)
        write_work(e,0x22d0,(180+i)&255)
        call(e,0x584d)
        a=snapshot(e,10)
        positions.append((int((a['x_pixels']-3584)*2),a['current_frame']-66))
    return positions


def check_defeats(updates,final_count):
    from probe_phase3b import sample_at
    from probe_castle_actors import call,write_work
    e=sample_at(14,26)
    e.mem[0x103c3c]=0x60
    call(e,0xc0be)
    for i in range(24):
        write_work(e,0x23d9+i,0)
    for addr in (0x2021,0x2f2f):
        write_work(e,addr,0)
    timeline=[]
    for count in range(16):
        write_work(e,0x3041,179)
        call(e,0x736c)
        assert e.read(0x23d9+10)&128
        e.cpu.x=10
        call(e,0xc7ee)
        assert e.read(0x2fc1+10)==37
        for _ in range(23):
            assert e.read(0x2f2f)==count and e.read(0x23d9+10)&128
            if not count:
                timeline.append(e.read(0x2ff1+10))
            call(e,0xc15e)
        assert e.read(0x2f2f)==count+1 and not e.read(0x23d9+10)
    assert timeline==[86]*3+[87]*5+[88]*5+[89]*5+[90]*5
    assert final_count==e.read(0x2f2f)
    defeats=0
    for j,row in enumerate(updates):
        for i in range(2):
            timer=row[20+i]
            if timer:
                assert not row[6+7*i]
                if timer==23:
                    assert updates[j-1][6+7*i]
                else:
                    assert updates[j-1][20+i]==timer+1
                if timer==1:
                    defeats+=1
        assert (updates[j+1][3] if j+1<len(updates) else final_count)==defeats
    assert defeats==16
    print('Trial defeat frames',len(timeline), 'completed',defeats)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--source',action='store_true',help='Compare motion against the PCE checkpoint')
    parser.add_argument('--observe-trial',action='store_true',help='Observe a complete first guard cycle without striking')
    args = parser.parse_args()
    if args.observe_trial: args.source=True
    measured=[set(),set(),set()]
    arrow_start=None
    bases={}
    if args.source:
        from probe_castle_actors import sample,lift_positions
        positions=list(lift_positions(600))
        compared=[set() for _ in range(3)]
        leap=list(sample(1,55))
        arrow=list(sample(7,32))
        flight=[delta>>4 for _,delta,_ in sample(4,128)]
    from test_story_frames import ActPlayback
    movie=ActPlayback(args.artifacts,14,15,16)
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(5)]
    start=2450
    widths=[]
    controls={}
    rides=set()
    for name in range(2):
        width,path,length=plan(name)
        widths.append(width)
        controls[name]={i:(right,i-first<hold) for first,end,hold,right in path for i in range(first,end)}
        start+=length+180
    widths.append(256)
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
                           if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    ram=None
    rows=[]
    seen=set()
    pages=set()
    actors={5:set(),34:set()}
    bells=[]
    pursuit=[]
    camera=[0,0]
    trial_log=[]
    final_count=[]
    page_frames={}
    ascent=[]
    poses=set()
    opened={}
    collected={}
    castle_items={}
    guards={}
    last_age=[0]*9
    arcs=[[] for _ in range(9)]
    strikes=set()
    pairs=set()
    # CD sound requests can stall one or more frames. Time the jump
    # against observed X, never write to emulated RAM.
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,video):
        nonlocal arrow_start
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
        if (scene in (5,34,35) and hp==24 and len(rows)>1 and rows[-2][1]==scene
                and rows[-2][5]==0 and rows[-2][-1]>10 and colors>10):
            gx.check_pickup_retry(ram,symbols,32,n)
        def byte(index):
            return ctypes.c_uint8.from_address(ram+(index^1)).value
        if args.source and scene in (5,34,35):
            r=(5,34,35).index(scene)
            t=word(symbols['lift_clock'])
            count=(2,4,2)[r]
            if word(symbols['room'])==r and word(symbols['lift_count'])==count and 0<t<len(positions):
                for j in range(count):
                    addr=symbols['lifts']+12*j
                    actual=word(addr),word(addr+2)
                    expected=positions[t][(0,2,6)[r]+j]
                    assert actual==expected,(n,r,t,j,actual,expected)
                compared[r].add(t)
        if scene in actors and word(symbols['room'])==(scene==34):
            r=int(scene==34)
            if colors>10:
                inv=symbols['campaign_items']+6
                castle_items[r]=(word(inv+10),word(inv+2))
                x=word(player)
                if (r==0 and x in (630,1972,2384)) or (r==1 and (x in (1923,1922,2434) or (x==1156 and hp>10))):
                    pressed.add((n+1,gx.BUTTONS['a']))
            t=word(symbols['lift_clock'])
            ride=byte(symbols['riding'])
            if ride and (r,ride) not in rides:
                rides.add((r,ride))
                gx.write_png(args.output/f'ride-{r}-{ride}.png',video)
            # Respawn resets the lift clock before processing the same input.
            if byte(symbols['stage_combat']+5):
                if byte(symbols['stage_combat']+6):
                    return
                t=0
            right,jump=controls[r].get(t,(1,0))
            if right: pressed.add((n+1,gx.BUTTONS['right']))
            if jump: pressed.add((n+1,gx.BUTTONS['b']))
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
        if args.source and scene in actors and word(symbols['room'])==(scene==34):
            if word(symbols['shot_dx']):
                y=word(symbols['shot_y'])
                if word(symbols['shot_dy'])==(-90&65535):
                    arrow_start=n,y+90
                if arrow_start and n-arrow_start[0]<len(arrow):
                    j=n-arrow_start[0]
                    assert (64+byte(symbols['arrow_pose']),y-arrow_start[1])==arrow[j][::2],(n,j)
                    measured[2].add(j)
            else:
                arrow_start=None
            for i in range(8):
                enemy=symbols['enemies']+12*i
                if not byte(enemy+9):
                    continue
                kind=byte(symbols['kind']+i)
                pose=byte(symbols['pose']+i)
                j=byte(symbols['strike']+i)-2
                rise=word(symbols['rise']+2*i)
                if kind==3 and j>=0:
                    frame,delta,_=leap[j]
                    assert (47+pose,rise)==(frame,delta&65535),(n,j,pose,rise)
                    measured[0].add(j)
                if kind==2 and rise:
                    j=(rise-1)&127
                    k=scene,byte(symbols['source_id']+i)
                    base=bases.setdefault(k,word(enemy+2)-flight[j])
                    assert word(enemy+2)==base+flight[j],(n,j)
                    measured[1].add(j)
        if scene in (5,34,35):
            for i in range(8):
                if byte(symbols['enemies']+i*12+9):
                    if scene in actors and word(symbols['room'])==(scene==34):
                        enemy=symbols['enemies']+12*i
                        dx=word(enemy)-word(player)
                        dy=word(enemy+2)-word(player+2)
                        if 2<=dx<=30 and -16<=dy<=16 and byte(symbols['stage_combat']+2)<=1:
                            pressed.add((n+1,gx.BUTTONS['a']))
                        actors[scene].add(byte(symbols['source_id']+i))
                    key=(byte(symbols['kind']+i),byte(symbols['pose']+i))
                    if key not in seen:
                        seen.add(key)
                        gx.write_png(args.output/f'enemy-{key[0]}-{key[1]}.png',video)
        if scene==22 and not byte(symbols['trial']) and word(symbols['width'])==3840:
            active=[]
            inv=symbols['campaign_items']+6
            x=word(player)
            if x in (390,3094):
                pressed.update((n+j,gx.BUTTONS['b']) for j in range(1,15))
            actor=symbols['enemies']+108
            if byte(actor+9) and not byte(symbols['talking']):
                pursuit.append((n,x+8,word(player+2)+16,word(actor)+8,word(actor+2)+16,
                                word(actor+4),word(actor+6),byte(symbols['pose']),byte(symbols['waiting']),
                                word(symbols['mirror_delay']),byte(actor+11),byte(symbols['loaded_face']),
                                *camera,word(symbols['mirror_seed'])))
                if not byte(symbols['waiting']) and 29<=word(actor)-x<=30 and word(player+6) and abs(word(actor+2)-word(player+2))<25:
                    pressed.update((n+1,gx.BUTTONS[k]) for k in ('down','b'))
                if byte(symbols['rotation'])<=3 and not byte(symbols['waiting']) and abs(word(actor)-x)<96:
                    gx.write_png(args.output/f'pursuit-{n}.png',video)
            camera[:]=word(symbols['camera_x']),word(symbols['camera_y'])
            for i in range(17):
                timer=byte(symbols['drop_ticks']+i)
                if timer==240 and i not in opened:
                    opened[i]=(n,x,byte(symbols['drop_kind']+i))
                    assert not (word(inv+(26 if i<16 else 0)) & (1<<(i%16)))
                if i in opened and i not in collected and word(inv+(26 if i<16 else 0)) & (1<<(i%16)):
                    collected[i]=(n,x,byte(symbols['pickup_fx']))

            for i in range(9):
                base=symbols['enemies']+12*i
                if byte(base+9)!=1 or not byte(symbols['guard_tick']+i):
                    continue
                age=byte(symbols['guard_tick']+i)
                if args.source and age!=last_age[i] and len(arcs[i])<300:
                    last_age[i]=age
                    arcs[i].append((word(player)+8,word(base)+8,word(symbols['guard_y2']+2*i),
                                    byte(symbols['guard_pose']+i)+53))
                guards.setdefault(i,(word(base+4)+88,byte(base+8)))
                if abs(word(base)-word(player))<=128:
                    active.append(i)
                    if byte(symbols['guard_pose']+i)==4:
                        strikes.add(i)
            if len(active)>1:
                pairs.add(tuple(active))
        if scene in (22,36):
            if byte(symbols['talking']):
                page=byte(symbols['dialog'])
                page_frames[page]=page_frames.get(page,0)+1
                if page_frames[page]==3:
                    pages.add(page)
                    gx.write_png(args.output/f'dialog-{page}.png',video)
            elif scene==36 and byte(symbols['trial']):
                if byte(symbols['pan']):
                    if not final_count: final_count.append(byte(symbols['cleared']))
                    value=word(symbols['ascent'])
                    if value and (not ascent or ascent[-1]!=value):
                        ascent.append(value)
                    return
                if word(symbols['camera_y'])!=288: return
                targets=[]
                entry=[n,word(player),hp,byte(symbols['cleared']),byte(symbols['spawn_clock']),byte(symbols['tick'])]
                for i in range(2):
                    a=symbols['enemies']+12*i
                    f=byte(symbols['guard_pose']+i)
                    age=byte(symbols['guard_tick']+i)
                    alive=byte(a+9)
                    entry.extend([alive,word(a),byte(a+8),f,age,word(a+4),word(a+6)])
                    if alive:
                        targets.append(word(a)-word(player))
                        if f not in poses or n%100==0:
                            poses.add(f)
                            gx.write_png(args.output/f'trial-{f}-{n}.png',video)
                entry.extend(byte(symbols['burst']+i) for i in range(2))
                if entry[3]==0 and entry[20] in (22,19,14,9,4):
                    gx.write_png(args.output/f'burst-{entry[20]}.png',video)
                trial_log.append(entry)
                if args.observe_trial:
                    if targets and word(player)>0:
                        pressed.add((n+1,gx.BUTTONS['left']))
                    return
                if targets:
                    dx=min(targets,key=abs)
                    attack=(len(trial_log)-1)%18==0
                    toward='right' if dx>0 else 'left'
                    away='left' if dx>0 else 'right'
                    if abs(dx)>28 or attack:
                        pressed.add((n+1,gx.BUTTONS[toward]))
                    elif abs(dx)<28:
                        pressed.add((n+1,gx.BUTTONS[away]))
                    if attack and abs(dx)<=32:
                        pressed.add((n+1,gx.BUTTONS['a']))
                return
            elif not byte(symbols['pan']):
                # Stay past the first landing to observe the reversal and the
                # next two uphill jumps without changing emulator memory.
                if scene==22 and args.source and 864<=word(player)<870 and len(arcs[0])<250:
                    return
                dx=word(symbols['enemies'])-word(player)
                if scene==22 or dx>26:
                    pressed.add((n+1,gx.BUTTONS['right']))
                elif dx<-26:
                    pressed.add((n+1,gx.BUTTONS['left']))
                if scene==22 and (372<=word(player)<=442 or 3070<=word(player)<=3150 or 3400<=word(player)<=3480):
                    if word(player) in (410,3116,3444):
                        pressed.add((n+1,gx.BUTTONS['a']))
                elif n%18==0:
                    pressed.add((n+1,gx.BUTTONS['a']))
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    sys.argv=['castle','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(13100 if args.observe_trial else start+(21600 if args.pal else 23000)),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'trial.csv',trial_log,fmt='%d',delimiter=',')
    print('Trial',poses,len(ascent),trial_log[-1:])
    updates=[r for i,r in enumerate(trial_log) if i and r[5]!=trial_log[i-1][5]]
    births=[j for j,r in enumerate(updates) if r[4]==0]
    assert births[0]==179,births
    assert all(b-a>=180 for a,b in zip(births,births[1:])),births
    if args.observe_trial:
        observed=[(r[11],r[9]) for r in updates[179:505]]
        expected=trial_reference()
        assert observed==expected,[(i,a,b) for i,(a,b) in enumerate(zip(observed,expected)) if a!=b][:5]
        print('Guard updates',len(observed))
        return
    assert len(births)>=16 and poses==set(range(7)),(births,poses)
    assert all(0<=r[6]+r[13]<=2 for r in trial_log)
    np.savetxt(args.output/'pursuit.csv',pursuit,fmt='%d',delimiter=',')
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    if args.source:
        print('Platform updates',list(map(len,compared)))
        assert min(map(len,compared))>=300
        print('PCE samples',list(map(len,measured)))
        assert measured==[set(range(n)) for n in (54,128,32)],measured
    print('rides',rides)
    assert {(0,1),(1,2)}<=rides
    print('actors',actors,sorted(seen))
    print('Castle stars',castle_items)
    assert castle_items[0][0] and castle_items[1][0]==castle_items[0][0] and castle_items[1][1]
    print('bells',len(bells),sorted(set(bells))[:10],bells[-2:])
    assert all(sum(p==j and d>0 for p,d,_,_ in bells)==90 for j in (1,2,3))
    assert set(q[2] for q in bells)==set(range(8))
    movie.finish()
    if args.source:
        check_pursuit(pursuit)
        check_castle_stars(args.artifacts)
    print(changes,'peak',max(r[-1] for r in rows))
    assert [c for _,c in changes]==[5,34,35,22,36,46,47,48,10]
    departure=[rows[i-1] for i in range(1,len(rows)) if rows[i][1]!=rows[i-1][1]]
    for row,width in zip(departure,widths):
        assert row[2]>=width-18 and row[4] and 0<row[5]<=24,row
    for scene,count in [(5,18),(34,28)]:
        assert actors[scene]==set(range(count)),actors[scene]
    print("Road patrols",guards,"attacks",strikes,"pairs",pairs)
    cells=[52,76,88,115,119,172,188,196,216]
    if args.source:
        from pack_phase4 import ROOT,read_mode1_user_sectors
        block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),504,40)
        assert cells==[block[0x980+i] for i in range(12,60) if block[0x9dc+i]==3]
        assert block[156+19*3+16]==6
        import struct
        stars=b''.join(struct.pack('>HHBBBx',block[0x980+i]*16+8,block[0x924+i]*16+8,
                                  block[0x9dc+i],0,1) for i in range(60,77))
        assert stars in (args.artifacts/'build/stage3b.mmd.elf').read_bytes()
        check_road_arcs(block,arcs)
    assert guards=={i:(x*16,6) for i,x in enumerate(cells)}
    assert (3,4) in pairs and strikes==set(range(9))
    print('Stars',opened,collected)
    assert opened[0][2]==2 and opened[14][2]==1
    for i in (0,14,16):
        assert collected[i][0]>opened[i][0] and collected[i][2]==16
    assert pages==set(range(9)),pages
    assert ascent==list(range(1024,4,-1)),(ascent[:4],ascent[-4:],len(ascent))
    assert final_count==[16]
    if args.source:
        check_defeats(updates,final_count[0])
    assert departure[3][2]>=3822 and departure[3][3]==448
    assert departure[4][5]>0
    print(sorted(seen))
    assert all((kind,pose) in seen for kind,count in enumerate([5,3,3,8]) for pose in range(count))
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
