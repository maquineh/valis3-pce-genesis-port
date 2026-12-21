"""Drive the eight phase 4 rooms with pad input, checking exits and color use."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx


def check_stars(artifacts):
    import struct
    from pack_phase4 import ROOT,read_mode1_user_sectors
    track=(ROOT/'build/extracted/data/track_02.bin').read_bytes()
    table=bytearray()
    placed={}
    shifted={(544,76),(544,77),(544,79),(544,82),(624,64),(624,70)}
    for sector,count in [(544,26),(584,27),(624,28)]:
        block=read_mode1_user_sectors(track,sector,40)
        stars=[]
        for j in range(60,92):
            room,row=divmod(block[0x924+j],32)
            kind=block[0x9dc+j]
            if kind:
                stars.append(struct.pack('>HBBBB',block[0x980+j]*16+8,row*16-24,kind,room,1))
                x,y,_,_,_=struct.unpack('>HBBBB',stars[-1])
                if (sector,j) in shifted:
                    x+=24
                if (sector,j)==(624,75):
                    y=120
                placed.setdefault((sector,room),[]).append((len(stars)-1,x,y,kind))
        assert len(stars)==count
        table.extend(b''.join(stars).ljust(28*6,b'\0'))
    assert table in (artifacts/'build/stage4a.mmd.elf').read_bytes()
    return placed


def cemetery_reference():
    from probe_castle_actors import (ROOT,
                                     call,write_work,write_u16,snapshot,signed8)
    from pack_phase4 import read_mode1_user_sectors
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),544,40)
    records=[[],[]]
    for index in range(12,60):
        y=block[0x924+index]
        records[y//32].append((block[0x980+index]*16+8,(y%16)*16-16,block[0x9dc+index]))
    cycles={}
    from probe_phase2 import capture
    for index,count in ((17,142),(29,24),(34,150),(43,150)):
        e=capture((544,0,5,0))
        e.mem[0x103c3c]=0x60
        for i in range(24):
            write_work(e,0x23d9+i,0)
        e.cpu.x=9
        e.cpu.y=index
        call(e,0x56d2)
        a=snapshot(e,9)
        write_u16(e,0x2568,0x2581,a['x_12_4_raw']+160)
        write_u16(e,0x2536,0x254f,a['y_12_4_raw'])
        samples=[]
        for t in range(count):
            write_work(e,0x22d0,t)
            call(e,0x584d)
            frame=snapshot(e,9)['current_frame']
            offset=(signed8(e.read(0x25b4+9))*256+e.read(0x259b+9))//16
            samples.append((0 if frame==255 else frame,offset))
        cycles[a['object_type']]=samples
    return records,cycles


def cave_block_reference():
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    e=capture((624,0,2,0))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=13
    call(e,0x56d2)
    origin=snapshot(e,9)
    write_u16(e,0x2568,0x2581,origin['x_12_4_raw']-60*16)
    write_u16(e,0x2536,0x254f,origin['y_12_4_raw'])
    for t in range(105):
        write_work(e,0x22d0,t)
        write_work(e,0x2022,2 if 32<=t<39 else 0)
        call(e,0x584d)
        if e.read(0x23f2+9)&1:
            yield snapshot(e,9)['current_frame']


def ricochet_reference(index):
    from probe_castle_actors import call,write_work,snapshot
    from probe_phase2 import capture
    e=capture((624,0,12,0))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=index
    call(e,0x56d2)
    for t in range(280):
        write_work(e,0x22d0,t&255)
        call(e,0x584d)
        q=snapshot(e,9)
        yield q['current_frame'],q['x_pixels'],q['y_pixels']-32


def cave_jump_reference(room,index,screen):
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    e=capture((624,room,screen,2*room))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=index
    call(e,0x56d2)
    origin=snapshot(e,9)
    write_u16(e,0x2568,0x2581,origin['x_12_4_raw']-60*16)
    write_u16(e,0x2536,0x254f,origin['y_12_4_raw'])
    for t in range(80):
        write_work(e,0x22d0,t)
        call(e,0x584d)
        if not e.read(0x23d9+9)&128:
            return
        q=snapshot(e,9)
        yield (q['current_frame'],abs(q['x_pixels']-origin['x_pixels']),
               q['y_pixels']-origin['y_pixels'])


def summon_reference():
    from probe_castle_actors import call,write_work,snapshot
    from probe_phase2 import capture
    e=capture((584,2,5,4))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=0
    call(e,0x56d2)
    write_work(e,0x2021,128)
    e.cpu.x=9
    call(e,0x9743)
    write_work(e,0x23d9+9,128)
    for t in range(300):
        write_work(e,0x22d0,t)
        call(e,0x584d)
        xs=[snapshot(e,j)['x_pixels']-1280 if e.read(0x23d9+j)&128 else None
            for j in range(10,16)]
        yield snapshot(e,9)['current_frame']-75,xs


def desert_reference(pattern=4):
    from probe_castle_actors import call,write_work,write_u16
    from probe_phase2 import capture
    emu=capture((584,0,10,0))
    emu.mem[0x103c3c]=0x60
    for i in range(51):write_work(emu,0x2a16+i,0)
    for lo,hi in ((0x2870+9,0x2889+9),(0x283e+9,0x2857+9)):write_u16(emu,lo,hi,4096)
    write_u16(emu,0x29e6,0x29e7,2048)
    write_u16(emu,0x29e8,0x29e9,1024)
    emu.cpu.x=9
    emu.cpu.a=pattern
    call(emu,0x6140)
    def offset(a,i):return emu.read(a+i)+256*emu.read(a+i+51)-4096
    for _ in range(72):
        if pattern==4:
            yield {emu.read(0x2d46+i):(offset(0x2dac,i),offset(0x2e12,i)) for i in range(23,27)}
        else:
            assert emu.read(0x2a16+26)
            yield offset(0x2dac,26),offset(0x2e12,26)
        call(emu,0x62ad)


def route(name):
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx'/f'phase4{name}.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    offset=136+640*32+56*(width//8+width//16+16)
    floor=data[offset:offset+width//8]
    from corridor_route import plan
    hazards={'c0':[(x,88) for x in (3824,3888,3952)],
             'c1':[(x,120) for x in (800,1056,1280)],
             'c2':[(x,40) for x in (128,288,448)]+[(1504,120)]}
    # Contact points on the original traversal. Prefer arcs above the
    # ground enemies and below the airborne ones.
    patrols={'a0':[(918,66),(1286,152),(1676,152),(1992,57),(2348,30),(2540,152),(2742,92),(2950,80)]}
    patrols['b0']=[(780,95),(960,135)]
    hazards['c0'] += [(640,136),(890,168),(1072,99),(2086,120),(3054,113)]
    result=plan(width,floor,name,ice=name in hazards,hazards=hazards.get(name,patrols.get(name,())))
    if name=='b1':
        result[1].append(((968-32)//2,4))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--source',action='store_true')
    parser.add_argument('--collect',choices=('ledges','ice'))
    args = parser.parse_args()
    targets=[(10,2208,136),(29,1568,136),(29,1824,120),(29,2080,136),(24,1680,136),(24,1760,120),(32,824,120)]
    ids=dict(zip(targets,(22,16,17,19,4,10,15)))
    targets=targets[-1:] if args.collect=='ice' else targets[:-1]
    collected=set()
    opened={}
    if args.source:
        placements=check_stars(args.artifacts)
        verified=set()
        records,cycles=cemetery_reference()
        checked={k:set() for k in cycles}
    if args.source:
        from pack_phase4 import ROOT,read_mode1_user_sectors
        block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),584,40)
        arcs=list(desert_reference())
        bolts={p:list(desert_reference(p)) for p in (10,11)}
        bolt_checks=set()
        summons=list(summon_reference())
        summon_checks=set()
        tracking={}
        arc_checks=set()
        spawns=[[],[],[]]
        for j in range(12,38):
            y=block[0x924+j]
            if y!=255:
                spawns[y//32].append((block[0x980+j]*16+8,(y%16)*16-16,block[0x9dc+j]&15))
        block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),624,40)
        leaps={(r,i):list(cave_jump_reference(r,j,x)) for r,i,j,x in (
            (0,0,12,2),(0,2,14,4),(0,5,17,8),(1,5,36,7),(2,7,44,6),(2,8,45,7))}
        leap_checks=set()
        bounces={i:list(ricochet_reference(i+12)) for i in range(8,15)}
        bounce_checks=set()
        block_frames=list(cave_block_reference())
        block_checks=set()
        blocking={}
        caves=[[],[],[]]
        for j in range(12,48):
            y=block[0x924+j]
            caves[y//32].append((block[0x980+j]*16+8,(y%16)*16-16,block[0x9dc+j]&15))
    cave_ids=[set(),set(),set()]
    desert=[set(),set(),set()]
    graves=[set(),set()]
    poses=set()
    from test_story_frames import ActPlayback
    movie=ActPlayback(args.artifacts,17)
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(8)]
    start=2450
    widths=[]
    jumps_at={}
    for name in 'a0 a1 b0 b1 b2 c0 c1 c2'.split():
        width,jumps,length=route(name)
        widths.append(width)
        stops={'a0':[2208],'a1':[1568,1824,2080],'c0':[1680,1760],'c1':[824]}
        if args.collect and name in stops and (name=='c1')==(args.collect=='ice'):
            cursor=0
            for x in stops[name]:
                tick=(x-40)//2+(0 if name=='c1' else 3)
                events.append(f'{start+cursor}:right:{tick-cursor}')
                cursor=tick
                delay=63 if name=='c0' else 38
                if name=='c0':
                    events.append(f'{start+tick+42}:b:18')
                start+=delay
            events.append(f'{start+cursor}:right:{length+30-cursor}')
            start-=delay*len(stops[name])
            length+=delay*len(stops[name])

        elif name=='b2':
            events.append(f'{start}:right:695')
            length+=1120
            events.append(f'{start+1815}:right:{length+30-1815}')
        elif name=='c2':
            # Pause on the ledge until the patrol completes its swing.
            events.append(f'{start}:right:564')
            length+=24
            events.append(f'{start+588}:right:{length+30-588}')
        elif name=='b0':
            # Hold near the first totem so both leftward arcs remain in view.
            events.append(f'{start}:right:1288')
            length+=99
            events.append(f'{start+1387}:right:{length+30-1387}')
        else:
            events.append(f'{start}:right:{length+30}')
        jumps_at[start]=(length,{32+2*i:hold for i,hold in jumps})
        events.extend(f'{start+i}:a:2' for i in range(0,length,11)
                      if (name!="b0" or not 416<=i<=515)
                      and (name!="b2" or not 650<=i<=1205)
                      # Let the patrol advance and swing without triggering a block.
                      and (name!="c2" or not 420<=i<=724))
        start+=length+180
    # Index long input scripts once instead of scanning every interval per button.
    pressed=set()
    for entry in events:
        frame,button,duration=gx.button_event(entry)
        pressed.update((n,button) for n in range(frame,frame+duration))
    gx.event_pressed=lambda events,n,key:(n,key) in pressed
    original=set(pressed)
    schedule=[(t,(length,buttons.copy())) for t,(length,buttons) in jumps_at.items()]
    rooms=(10,29,23,30,31,24,32,33)
    stars={}
    addresses={}
    for module in ('stage4a',):
        symbols=(args.artifacts/f'build/{module}.mmd.elf.sym').read_text()
        addresses[module]={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
                           if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    ram=None
    rows=[]
    seen=set()
    duel=[]
    guard=[]
    pages=set()
    previous={}
    crossings=set()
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
        if scene in rooms and colors>10:
            index=rooms.index(scene)
            if args.source and scene not in verified and hp and word(player)>40 and word(player)<100:
                key=((544,584,624)[(index>=2)+(index>=5)],(0,1,0,1,2,0,1,2)[index])
                for i,x,y,kind in placements.get(key,[]):
                    addr=symbols['room_stars']+6*i
                    assert (word(addr),word(addr+2))==(x,y*256+kind),(key,i,x,y)
                verified.add(scene)
            inv=symbols['campaign_items']+6
            stars[scene]=tuple(word(inv+i*2) for i in (10,9,14,12,15,20))
            if len(rows)>1 and rows[-2][1]==scene and rows[-2][5]==0 and hp==24 and word(player)<=34:
                # Rewind the input plan to this room when a life is lost.
                offset=n-schedule[index][0]
                pressed.clear()
                pressed.update((t+offset,key) for t,key in original if t>=schedule[index][0])
                jumps_at.clear()
                for first,(length,buttons) in schedule[index:]:
                    jumps_at[first+offset]=(length,buttons.copy())
        for first,(length,buttons) in jumps_at.items():
            if first<=n+1<first+length+30 and word(player+6):
                hold=buttons.pop(word(player),0)
                pressed.update((n+1+i,gx.BUTTONS['b']) for i in range(hold))
        def byte(index):
            return ctypes.c_uint8.from_address(ram+(index^1)).value
        if args.collect and scene in rooms:
            for target in targets:
                if target[0]!=scene: continue
                i=ids[target]
                if byte(symbols['drop_ticks']+i)==240:
                    opened.setdefault(target,[]).append(n)
        if args.collect and scene in rooms and byte(symbols['pickup_fx'])==16:
            key=(scene,word(symbols['fx_x']),word(symbols['fx_y']))
            if key in targets:
                i=ids[key]
                slot,bit=(9,i-13) if i>=16 else (15,i)
                assert key in opened and opened[key][-1]<n and word(inv+slot*2)&(1<<bit),key
                if scene==32:
                    # The first drop is left behind on death. A fresh hit
                    # after the retry must open the same star again.
                    assert n-opened[key][0]>240 and len(opened[key])>=2, opened
                collected.add(key)
                print('Collected',n,key,flush=True)
        sector=word(symbols['sector'])
        if scene in (10,29) and sector==544 and word(symbols['room'])==int(scene==29):
            r=int(scene==29)
            for i in range(8):
                actor=symbols['grave']+26*i
                kind=byte(actor+18)
                if not kind:
                    continue
                index=byte(actor+19)
                frame=byte(actor+22)
                if frame and frame not in poses:
                    gx.write_png(args.output/f'cemetery-{frame}.png',video)
                    poses.add(frame)
                graves[r].add(index)
                if not args.source:
                    continue
                x,y,source_kind=records[r][index]
                assert kind==source_kind,(n,r,index,kind,source_kind)
                if kind!=6:
                    assert word(actor+12)==x
                if kind in cycles:
                    tick=word(actor+16)
                    if kind==3 and (not tick or byte(actor+25)):
                        continue
                    j=(tick or len(cycles[kind]))-1
                    assert (frame,word(actor+14)-y)==cycles[kind][j],(n,r,index,kind,tick,frame,y,word(actor+14))
                    checked[kind].add(j)
        if scene in (23,30,31,24,32,33) and sector in (584,624):
            base=word(symbols['zone_base'])
            for i in range(3):
                addr=symbols['swords']+10*i
                life=byte(addr+6)
                x=(base*16+word(addr))&65535
                if i in previous:
                    frame,old_scene,old_base,ttl,next_x=previous[i]
                    if frame==n-1 and scene==old_scene and (base>>8)==(old_base>>8)+1 and ttl>1:
                        assert (life,x)==(ttl-1,next_x),(n,scene,i,life,x,ttl,next_x)
                        crossings.add(sector)
                previous[i]=(n,scene,base,life,(x+word(addr+4))&65535)
            enemies=symbols['stage_enemies']
            if scene==31 and byte(symbols['ice_active'])==2:
                life=byte(enemies+20)
                pose=byte(symbols['guard_pose'])
                tick=word(symbols['guard_tick'])
                shot=byte(symbols['guard_shot'])
                guard.append((n,life,pose,tick,shot))
                # Dodge both bolts and the charge before watching the summons.
                if tick in (72,215,300) and life:
                    pressed.update((n+j,gx.BUTTONS['b']) for j in range(1,19))
                if args.source and life:
                    if 363<=tick<663:
                        t=tick-363
                        expected,positions=summons[t]
                        assert pose==expected,(tick,pose,expected)
                        if t<128:
                            addr=symbols['rising']
                            actual=[byte(addr+2*j) if byte(addr+2*j+1) else None for j in range(6)]
                            assert actual==positions,(tick,actual,positions)
                        summon_checks.add(t)
                    addr=symbols['column_shots']
                    for pattern,release in ((11,66),(10,215)):
                        dt=tick-release
                        if 0<=dt<72:
                            assert byte(addr+6)
                            actual=word(addr)-200*16,word(addr+2)-176*16
                            assert actual==bolts[pattern][dt],(n,pattern,dt,actual)
                            bolt_checks.add((pattern,dt))
                if tick in (15,68,176,217,318,430,484,552) and life:
                    gx.write_png(args.output/f'guard-{tick}.png',video)
                return
            if scene==33 and byte(symbols['ice_active'])==1:
                pose=byte(symbols['ice_pose'])
                tick=word(symbols['ice_tick'])
                life=byte(enemies+12+8)
                shot=byte(symbols['column_shots']+6)
                if not any(entry[1]==pose for entry in duel) or (life and tick in (103,176)):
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
                if life and tick in (96,145):
                    # The second volley aims from above. Start descending
                    # before it fires to draw both shots over the landing.
                    pressed.update((n+j,gx.BUTTONS['b']) for j in range(1,19 if tick==96 else 12))
                if any(q[0]==240 for q in duel) and life:
                    if word(player)<widths[-1]-116:
                        pressed.add((n+1,gx.BUTTONS['right']))
                    if n%11==0:
                        pressed.add((n+1,gx.BUTTONS['a']))
                return
            visible=[]
            if sector==584 and scene in (23,30,31) and word(symbols['room'])==(23,30,31).index(scene):
                if args.source:
                    for j in range(10):
                        addr=symbols['sand']+6*j
                        vx=byte(addr+4)
                        if not vx:
                            tracking.pop(j,None)
                            continue
                        if j not in tracking:
                            tracking[j]=(n,word(addr),word(addr+2)+768)
                        first,x,y=tracking[j]
                        t=n-first
                        if t<len(arcs):
                            actual=(word(addr)-x,word(addr+2)-y)
                            assert actual==arcs[t][vx],(n,j,t,vx,actual,arcs[t][vx])
                            arc_checks.add((t,vx))
                            if t==20 and j==0:
                                gx.write_png(args.output/f'volley-{first}.png',video)
                for i in range(8):
                    actor=symbols['grave']+26*i
                    kind=byte(actor+18)
                    if kind:
                        room=word(symbols['room'])
                        index=byte(actor+19)
                        desert[room].add(index)
                        if args.source:
                            x,y,expected=spawns[room][index]
                            assert kind==expected,(n,index,kind,expected)
                            if word(actor+16)==1:
                                assert abs(word(actor+12)-x)<=1 and word(actor+14)==y,(n,x,y,index)
                        visible.append((kind,byte(actor+22)))
            if sector==624 and scene in (24,32,33) and word(symbols['room'])==(24,32,33).index(scene):
                room=word(symbols['room'])
                for i in range(8):
                    actor=symbols['grave']+26*i
                    kind=byte(actor+18)
                    if not kind:
                        continue
                    index=byte(actor+19)
                    cave_ids[room].add(index)
                    if args.source:
                        x,y,expected=caves[room][index]
                        assert kind==expected,(n,index,kind,expected)
                        if kind==3 and byte(actor+24)==2:
                            t=byte(actor+25)-1
                            assert byte(actor+22)==block_frames[t]
                            state=word(actor+12),word(actor+14),byte(actor+20)
                            if t==0:
                                blocking[room,index]=state
                            assert state==blocking[room,index],(n,room,index,t,state,blocking[room,index])
                            block_checks.add(t)
                        if kind==4:
                            t=word(actor+16)-1
                            if t<len(bounces[index]):
                                actual=byte(actor+22),word(actor+12),word(actor+14)
                                assert actual==bounces[index][t],(n,index,t,actual,bounces[index][t])
                                bounce_checks.add((index,t))
                        if kind==6 and byte(actor+24):
                            t=byte(actor+25)-1
                            actual=(byte(actor+22),abs(word(actor+12)-x),word(actor+2)/16-y)
                            ref=leaps[room,index]
                            assert actual==ref[t],(n,room,index,t,actual,ref[t])
                            leap_checks.add((room,index,t))
                        if word(actor+16)==1:
                            assert abs(word(actor+12)-x)<=1
                            offset=leaps[room,index][0][2] if kind==6 else {4:1,5:-1}.get(kind,0)
                            assert word(actor+14)==y+offset
                    visible.append((kind,byte(actor+22)))
                if any(byte(symbols['sand']+6*i+4) for i in range(10)):
                    visible.append((0,63))
            for kind,pose in visible:
                key=(sector,kind,pose)
                if key not in seen:
                    seen.add(key)
                    gx.write_png(args.output/f'{sector}-{kind}-{pose}.png',video)
        if n%250==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
    frames={'ledges':14500,'ice':17000}.get(args.collect,start+12600)
    sys.argv=['stage4','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(frames),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        frame,_,duration=gx.button_event(event)
        if frame+duration>frames:
            continue
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',header='frame,scene,x,feet,grounded,hp,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    if args.collect:
        print(changes, 'peak',max(r[-1] for r in rows))
        assert max(r[-1] for r in rows)<=61
        assert collected==set(targets),set(targets)-collected
        return
    print('Stars',stars)
    assert set(stars)==set(rooms)
    if args.source: assert verified==set(rooms), verified
    for a,b in zip(rooms,rooms[1:]):
        assert all(x&y==x for x,y in zip(stars[a],stars[b])),(a,b)
    assert all(stars[33])
    print('Guardian',len(guard),sorted(set(r[1] for r in guard)),sorted(set(r[2] for r in guard)))
    if args.source:
        print('Guard bolts',len(bolt_checks))
        assert len(bolt_checks)==144
        assert len(summon_checks)==300
    assert guard[0][1]==120 and guard[-1][1]==0
    assert {r[4] for r in guard}=={0,10,14}
    print('Cemetery',list(map(len,graves)),sorted(poses))
    if args.source:
        print('Hazards',{k:len(v) for k,v in checked.items()})
        for kind,cycle in cycles.items():
            assert checked[kind]==set(range(len(cycle)-(kind==3))),kind
    assert graves==[set(range(21)),set(range(27))],graves
    assert crossings=={584,624},crossings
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
    if args.source:
        print('Arc checks',len(arc_checks))
        # Totem feet are at 224. Low arcs exit below the viewport
        # before update 72. Check every position up to the culling line.
        expected={(t,vx) for t,points in enumerate(arcs)
                  for vx,(_,dy) in points.items() if 224*16+dy<240*16}
        assert arc_checks==expected,(expected-arc_checks,arc_checks-expected)
    print('Desert',desert)
    assert desert==[set(range(k)) for k in (11,9,5)]
    for kind,frames in ((1,range(58,64)),(3,(41,42,43,45,47,48)),(4,(70,72,73,74)),
                        (5,range(64,70)),(6,range(50,58))):
        assert all((584,kind,f) in seen for f in frames),kind
    if args.source:
        expected={(r,i,t) for (r,i),seq in leaps.items() for t in range(len(seq))}
        print('Block frames',len(block_checks))
        assert block_checks==set(range(69))
        print('Ricochets',[sum(j==i for j,t in bounce_checks) for i in bounces])
        assert {i for i,t in bounce_checks}==set(bounces)
        print('Cave jumps',len(leap_checks))
        assert leap_checks==expected,expected-leap_checks
    print('Caves',cave_ids)
    assert cave_ids==[set(range(k)) for k in (19,6,11)]
    for kind,frames in ((0,[63]),(3,range(41,49)),(4,range(51,58)),(5,(49,50)),
                        (6,range(58,63)),(7,[68])):
        assert all((624,kind,f) in seen for f in frames),kind
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
