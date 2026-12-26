"""Drive the whole forest and lake through the passenger menu into STG2C."""
import argparse
import ctypes
from pathlib import Path
import sys
import numpy as np
import test_megacd_libretro as gx
from corridor_route import plan


def strike_reference():
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    e=capture((424,0,0,8))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    def run(dx,dy,left,count=8):
        e.cpu.x=9
        e.cpu.y=15
        call(e,0x56d2)
        actor=snapshot(e,9)
        x=actor['x_12_4_raw']
        y=actor['y_12_4_raw']
        write_u16(e,0x2568,0x2581,x+(-256 if left else 256))
        write_u16(e,0x2536,0x254f,y)
        for a,v in ((0x2906+9,1),(0x238d,24),(0x24eb,0),(0x2026,0),(0x2398,0),(0x23a0,0),(0x2378,0)):
            write_work(e,a,v)
        cycle=[]
        for t in range(count):
            if t==7:
                write_u16(e,0x2568,0x2581,x+16*dx)
                write_u16(e,0x2536,0x254f,y+16*dy)
            call(e,0x584d)
            cycle.append((snapshot(e,9)['current_frame'],e.read(0x238d)))
        return cycle
    for left in (False,True):
        center=-16 if left else 16
        for dx in (-192,-191,191,192):
            assert run(center+dx,0,left)[7][1]==(20 if abs(dx)<192 else 24)
        for dy in (-256,-255,255,256):
            assert run(center,dy-16,left)[7][1]==(20 if abs(dy)<256 else 24)
        cycle=run(center,0,left,40)
        assert all(hp==(24 if t<7 else 20) for t,(_,hp) in enumerate(cycle))
    return [f for f,_ in cycle]



def tower_damage_reference(cham):
    """Probe both sides of all four contact edges in the resident routine."""
    from probe_castle_actors import call,write_work,write_u16
    from probe_phase2 import capture
    import struct
    emu=capture((424,0,0,8))
    # Return immediately from the sound driver in this isolated RAM copy.
    assert emu.cpu.mpr[3]==0x81
    emu.mem[0x103c3c]=0x60
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx/keep_actors.bin').read_bytes()
    for j in range(51):
        write_work(emu,0x2a16+j,0)
    amounts=set()
    for i,kind in enumerate((0,3,4,5)):
        for j in range(24):
            write_work(emu,0x23d9+j,0)
        emu.cpu.x=9
        emu.cpu.a=kind
        call(emu,0x5765)
        off=844*32+28*6+i*9
        y,x,h,w=struct.unpack_from('bbBB',data,off)
        assert data[off+4:off+8]==bytes(emu.read(a+9) for a in (0x267c,0x2695,0x26ae,0x26c7))
        hit=data[off+8]+int(cham)
        amounts.add(hit)
        for center,extent in ((24,22),(16,14),(8,8)):
            for axis,radius in enumerate((w+3,h+extent)):
                for side in (-1,1):
                    for outside in (0,1):
                        dx=x+(side*(radius+outside) if axis==0 else 0)
                        dy=y+center+(side*(radius+outside) if axis==1 else 0)
                        for a,v in ((0x238d,24),(0x24eb,0),(0x2021,0),(0x2398,int(center==8)),(0x26f9+9,12),(0x24ec+9,0),(0x23a0,0),(0x2026,16 if center==16 else 0),
                                    (0x2378,int(cham)),(0x23d9+9,128),(0x246f+9,42)):
                            write_work(emu,a,v)
                        write_u16(emu,0x2536,0x254f,4096+16*dy)
                        write_u16(emu,0x2568,0x2581,4096+16*dx)
                        write_u16(emu,0x2870+9,0x2889+9,4096)
                        write_u16(emu,0x283e+9,0x2857+9,4096)
                        call(emu,0xc23c)
                        expected=(24,0) if outside else (24-hit,90)
                        actual=emu.read(0x238d),emu.read(0x24eb)
                        if center==8:
                            expected=(12,0) if outside else (9,10)
                            actual=emu.read(0x26f9+9),emu.read(0x24ec+9)
                        assert actual==expected,(kind,dx,dy,actual,expected)
    return amounts


def tower_bolt_reference(left):
    from probe_castle_actors import call,write_work,write_u16
    from probe_phase2 import capture
    emu=capture((424,0,0,8))
    emu.mem[0x103c3c]=0x60
    for i in range(51):
        write_work(emu,0x2a16+i,0)
    write_work(emu,0x23f2+9,128 if left else 0)
    for lo,hi in ((0x2870+9,0x2889+9),(0x283e+9,0x2857+9)):
        write_u16(emu,lo,hi,4096)
    write_u16(emu,0x29e6,0x29e7,2048)
    write_u16(emu,0x29e8,0x29e9,2048)
    emu.cpu.x=9
    emu.cpu.a=5
    call(emu,0x6140)
    for t in range(48):
        def offset(a):
            return (emu.read(a+26)+256*emu.read(a+77)-4096)//8
        assert emu.read(0x2a16+26)
        yield offset(0x2dac),offset(0x2e12)//2
        call(emu,0x62ad)


def tower_reference():
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    poses={}
    shots=[]
    for record,count in ((13,287),(15,56),(12,158)):
        e=capture((424,0,0,8))
        for i in range(24):
            write_work(e,0x23d9+i,0)
        e.cpu.x=9
        e.cpu.y=record
        call(e,0x56d2)
        a=snapshot(e,9)
        x,y=a['x_12_4_raw'],a['y_12_4_raw']
        write_u16(e,0x2568,0x2581,x+256)
        write_u16(e,0x2536,0x254f,y)
        cycle=[]
        for t in range(count):
            write_work(e,0x22d0,t&255)
            call(e,0x584d)
            cycle.append(snapshot(e,9)['current_frame'])
            if record==13 and t>=248:
                group=[snapshot(e,j) for j in range(10,14)]
                shots.append([(a['x_12_4_raw']-x,a['y_12_4_raw']-y,a['current_frame']) for a in group])
        poses[{13:3,15:4,12:5}[record]]=cycle
    return poses,shots


def forest_loader():
    """Return the sector 384 records selected at each camera column."""
    from functools import lru_cache
    from probe_castle_actors import call,write_work,write_u16
    from probe_phase2 import capture
    emu=capture((384,0,0,0))
    @lru_cache(None)
    def eligible(column):
        write_u16(emu,0x29e6,0x29e7,column*256)
        for i in range(24):
            write_work(emu,0x23d9+i,0)
        emu.mem[0x10aa38+12:0x10aa38+34]=bytes(22)
        call(emu,0x55f4)
        return {i for i in range(22) if emu.read(0xaa38+12+i)&128}
    return eligible


def flight_probe():
    from probe_castle_actors import call,write_work,write_u16,signed8
    from probe_phase2 import capture
    emu=capture((384,0,2,0))
    def velocity(kind,dx,dy):
        emu.cpu.x=9
        emu.cpu.y=14 if kind==4 else 15
        call(emu,0x56d2)
        for lo,hi,value in [(0x2568,0x2581,dx),(0x2536,0x254f,dy)]:
            write_u16(emu,lo,hi,4096+value)
        write_u16(emu,0x2870+9,0x2889+9,4096)
        write_u16(emu,0x283e+9,0x2857+9,4096)
        write_work(emu,0x251e+9,0)
        write_work(emu,0x27c1+9,kind==5)
        write_work(emu,0x23d9+9,0x84)
        emu.cpu.x=9
        call(emu,0x880d if kind==4 else 0x8844)
        return signed8(emu.read(0x24ba+9)),signed8(emu.read(0x24a1+9))
    return velocity


def forest_reference():
    """Run one source object per class, with the player 60 pixels to its left."""
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    cycles={}
    for kind,page,record,count in [(3,5,22,14),(4,2,14,10),(5,2,15,10),(6,1,12,44)]:
        emu=capture((384,0,page,0))
        for i in range(24):
            write_work(emu,0x23d9+i,0)
        emu.cpu.x=9
        emu.cpu.y=record
        call(emu,0x56d2)
        x=snapshot(emu,9)['x_12_4_raw']
        write_u16(emu,0x2568,0x2581,x-960)
        write_u16(emu,0x2536,0x254f,176*16)
        cycles[kind]=[]
        for t in range(count):
            write_work(emu,0x22d0,t)
            call(emu,0x584d)
            cycles[kind].append(snapshot(emu,9)['current_frame'])
    write_work(emu,0x2906+9,1)
    arc=[]
    for t in range(32):
        write_work(emu,0x22d0,t+44)
        call(emu,0x584d)
        a=snapshot(emu,9)
        if not t:
            origin=a['y_12_4_raw']
        arc.append((a['current_frame'],(a['y_12_4_raw']-origin)))
    return cycles,arc


def lake_motion():
    from probe_castle_actors import call,write_work,snapshot
    from probe_phase2 import capture
    emu=capture((384,1,2,2))
    for i in range(24):
        write_work(emu,0x23d9+i,0)
    emu.cpu.x=9
    emu.cpu.y=34
    call(emu,0x56d2)
    for t in range(48):
        write_work(emu,0x22d0,t)
        call(emu,0x584d)
        actor=snapshot(emu,9)
        yield actor['current_frame']-74,int(actor['y_pixels'])-544


def check_zone_stars(artifacts):
    import struct
    from pack_phase4 import ROOT,read_mode1_user_sectors
    track=(ROOT/'build/extracted/data/track_02.bin').read_bytes()
    for module,sector,count in [('stage2b',384,29),('stage2c',424,31)]:
        block=read_mode1_user_sectors(track,sector,40)
        stars=[]
        for i in range(60,92):
            x,y=block[0x980+i]*16+8,block[0x924+i]*16+8
            kind=block[0x9dc+i]
            if not kind:
                continue
            if sector==384:
                room,y=divmod(y,512)
                y-=32
            else:
                room,x=divmod(x,512)
            stars.append(struct.pack('>HBBBB' if sector==384 else '>HHBBBx',x,y,kind,room,1))
        assert len(stars)==count
        assert b''.join(stars) in (artifacts/f'build/{module}.mmd.elf').read_bytes()
        print(module,'stars',count)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--cham',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--keep',action='store_true')
    parser.add_argument('--source',action='store_true')
    parser.add_argument('--backtrack',action='store_true')
    parser.add_argument('--retry',action='store_true',help='Climb without attacking until the first retry')
    args=parser.parse_args()
    if args.retry: args.keep=True
    retries=[]
    leg=0
    loaded={}
    prior=set()
    last_camera=0
    star_flags={}
    motion_ref=list(lake_motion()) if args.source else []
    if args.source:
        cycles,arc=forest_reference()
        aim=flight_probe()
        eligible=forest_loader()
    bearings=set()
    previous={}
    hud_samples=set()
    records=set()
    frames=set()
    jumps_seen=set()
    origins={}
    leaps=set()
    sites=set()
    path=[]
    pages=set()
    motion=[]
    if args.keep:
        damage_seen=set()
        bolts={}
        flight_steps=set()
        slide_frames=set()
        slide_hits=set()
        tower_ids=set()
        tower_frames=set()
        seed_samples=set()
        release={}
        cycles_seen={3:set(),4:set(),5:set()}
        if args.source:
            damage_expected=tower_damage_reference(args.cham)
            bolt_ref=[list(tower_bolt_reference(left)) for left in (False,True)]
            tower_cycles,volley=tower_reference()
            swing=strike_reference()
            strikes=set()
        from test_story_frames import ActPlayback
        movie=ActPlayback(args.artifacts,13)
        from keep_route import route
        path=route()
        full_path=path.copy()
        symbols=(args.artifacts/'build/stage2c.mmd.elf.sym').read_text()
        keep={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
              if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx/forest.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    _,jumps,_=plan(width,data[-(width//8):],'forest')
    buttons={32+2*i:hold for i,hold in jumps}
    sym=(args.artifacts/'build/stage2b.mmd.elf.sym').read_text()
    addr={v[2]:int(v[0],16)&65535 for line in sym.splitlines()
          if len(v:=line.split())==3 and v[1] in ('b','B','A')}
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
        nonlocal leg,prior,last_camera
        if n<2450:
            return
        w,h,pitch,fmt,raw=video
        assert fmt==2
        colors=np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel()))
        byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
        word=lambda a:ctypes.c_uint16.from_address(ram+a).value
        scene=byte(0xf500)
        if colors>10 and scene in (4,37,38,6,39,8,40,9,20):
            collected=addr['campaign_items']+6
            masks=tuple(word(collected+2*i) for i in (0,4,6,8))
            if masks!=star_flags.get(scene):
                star_flags[scene]=masks
        if args.keep:
            movie.check(scene,n,video,ram)
        if args.keep and scene in (6,39,8,40,9):
            player=keep['stage_player']
            x=word(player)
            feet=word(player+2)+16
            page=byte(keep['script'])
            hp=byte(keep['stage_combat'])
            rows.append((n,scene,x,feet,hp,page,len(path),byte(keep['cham']),colors))
            if colors<=1 or n<5950:
                return
            if scene in (6,39) and rows[-2][1]==scene and 0<hp<rows[-2][4]<=24:
                damage_seen.add(rows[-2][4]-hp)
                assert byte(keep['stage_combat']+1)==90,(n,hp)
            if scene in (6,39,8,40) and word(keep['camera_y'])<=2336:
                for i in range(8):
                    g=keep['guards']+8*i
                    kind=byte(g+2)
                    if kind not in (3,4,5):
                        continue
                    age=word(g)
                    index=byte(g+3)
                    frame=byte(g+6)
                    tower_ids.add(index)
                    if frame not in tower_frames:
                        gx.write_png(args.output/f'tower-{frame}.png',video)
                    tower_frames.add(frame)
                    if args.source and kind==4 and frame>=54:
                        j=(byte(g+4) or 40)-1
                        assert swing[j]==frame,(n,index,j,frame)
                        strikes.add(j)
                    if args.source and (kind!=4 or not byte(g+4)) and (kind!=5 or age):
                        j=(age or len(tower_cycles[kind]))-1
                        if kind==4 and frame>=54:
                            continue
                        assert tower_cycles[kind][j]==frame,(n,index,kind,age,frame)
                        cycles_seen[kind].add(j)
                if args.source:
                    for i in range(4):
                        ptr=keep['bolts']+6*i
                        speed=byte(ptr+4)
                        if not speed:
                            bolts.pop(i,None)
                            continue
                        bx,by=word(ptr),word(ptr+2)
                        if i not in bolts:
                            for j in range(8):
                                g=keep['guards']+8*j
                                if byte(g+2)==5 and word(g)==129:
                                    enemy=keep['enemies']+12*j
                                    ex,ey=2*(word(enemy)+8),word(enemy+2)+16
                                    if ((bx-ex)&65535)==(bolt_ref[speed>127][0][0]&65535) and by==ey-33:
                                        bolts[i]=(ex,ey,0,bx)
                                        break
                        if i in bolts:
                            ex,ey,t,last=bolts[i]
                            t+=int(bx!=last)
                            if t<48:
                                dx,dy=bolt_ref[speed>127][t]
                                assert (bx,by)==((ex+dx)&65535,ey+dy)
                                flight_steps.add(t)
                            bolts[i]=(ex,ey,t,bx)
                    for i in range(6):
                        s=keep['seeds']+10*i
                        j=byte(s+8)-1
                        if not 0<=j<22:
                            continue
                        dx=ctypes.c_int8.from_address(ram+((keep['seed_dx']+i)^1)).value
                        k=(2,-2,3,-3).index(dx)
                        dy=ctypes.c_int16.from_address(ram+s+4).value
                        if j==0:
                            release[i]=word(s)
                        offset=(word(s)-release[i])*8
                        assert (offset,dy-512)==volley[j][k][:2],(n,j,k,offset,dy)
                        seed_samples.add((j,k))
            if n%120==0 or page and page not in pages:
                gx.write_png(args.output/f'keep-{n}.png',video)
            if page:
                pages.add(page)
                return
            if scene in (6,39) and hp==24 and rows[-2][4]==0 and (x,feet)==(248,2496):
                gx.check_pickup_retry(ram,keep,31,n)
                retries.append(n)
                motion.clear()
                path[:]=full_path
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
                if x==194 and word(player+6):
                    keys.update((n+1,gx.BUTTONS[k]) for k in ('down','b'))
                if byte(player+8):
                    slide_frames.add(byte(player+8))
                    assert byte(keep['enemies']+8)==(9 if byte(player+10) else 12)
                    if byte(player+10):
                        slide_hits.add(byte(player+10))
                keys.add((n+1,gx.BUTTONS['right']))
            if args.retry and not retries and scene in (6,39):
                return
            healing=(x==32 and 1200<=feet<=1312) or (x==412 and 700<=feet<=800)
            if scene not in (8,40) and (feet in (1244,732) if healing else n%(20 if args.pal and args.backtrack else 18)==0):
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
        if scene==4 and colors>1:
            # Sample stable frames so RAM and the last VBlank agree.
            if colors>20 and len(rows)>=2 and all(r[1]==4 and r[4]==hp for r in rows[-2:]):
                pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
                bars=pixels[10,32:128:4]
                assert np.all(bars[:hp]) and not np.any(bars[hp:]),(n,hp,bars)
                assert np.any(pixels[40:48]) and np.any(pixels[96:104]),(n,x)
                if x==width-32:
                    gx.write_png(args.output/f"exit-{n}.png",video)
                hud_samples.add(hp)
            current=set()
            for i in range(8):
                ptr=addr['woodland']+16*i
                index,kind,pose,tick,delay,turn,jump=[byte(ptr+j) for j in range(8,15)]
                if kind not in (3,4,5,6):
                    continue
                current.add(index)
                if index not in prior:
                    if args.source:
                        assert index in eligible(last_camera//16),(n,x,index,last_camera)
                    loaded.setdefault(index,[]).append((leg,x))
                if tick==255:
                    continue
                records.add(index)
                frame={3:63,4:54,5:54,6:58}[kind]+pose
                if frame not in frames:
                    gx.write_png(args.output/f'forest-{frame}.png',video)
                frames.add(frame)
                if not args.source:
                    continue
                if kind in (4,5) and previous.get(index)!=(tick,delay,turn):
                    # A double PAL update can consume one delay tick on spawn.
                    spawned=delay==28 and previous.get(index,(0,0,0))[1]!=29
                    previous[index]=(tick,delay,turn)
                    if spawned or delay==29 or (kind==5 and turn==29):
                        enemy=addr['enemies']+12*i
                        signed=lambda v:v if v<32768 else v-65536
                        vx,vy=(signed(word(ptr+j)) for j in (4,6))
                        dx=(x-word(enemy))*16-word(ptr)+vx
                        dy=(word(player+2)-signed(word(enemy+2)))*16-word(ptr+2)+vy
                        expected=aim(kind,dx,dy)
                        assert (vx,vy)==expected,(n,index,dx,dy,vx,vy,expected)
                        bearings.add((index,dx,dy))
                if not jump:
                    # PAL can advance directly from standing to jump 3.
                    origins[index]=16*word(addr['enemies']+12*i+2)+word(ptr+2)
                    assert cycles[kind][tick-1]==frame,(n,index,tick,frame)
                elif 2<=jump<=33:
                    y=16*word(addr['enemies']+12*i+2)+word(ptr+2)
                    if jump==2:
                        origins[index]=y
                    elif jump==3 and args.pal and y-origins[index]!=arc[1][1]:
                        # PAL can hide takeoff. One 3/4 px step on a half slope.
                        shift=y-origins[index]-arc[1][1]
                        assert abs(shift)==6,(n,index,shift)
                        origins[index]+=shift
                    j=jump-2
                    assert (frame,y-origins[index])==arc[j],(n,index,j,frame,y,origins)
                    jumps_seen.add(j)
            prior=current
            last_camera=word(addr["camera_x"])
        if scene in (37,38) and not page and colors>1 and 32<=boat<=2512:
            age=byte(addr['age'])
            slot=byte(addr['section'])
            if 1<=age<=48 and slot<7 and byte(addr['enemies']+9):
                site=word(addr['enemies'])
                pose=byte(addr['pose'])
                feet=word(addr['enemies']+2)+16
                if motion_ref:
                    assert motion_ref[age-1]==(pose,feet),(n,age,pose,feet,motion_ref[age-1])
                if pose==2 and site not in sites:
                    gx.write_png(args.output/f'leap-{site}.png',video)
                if pose==2:
                    sites.add(site)
                leaps.add(age)
        rows.append((n,scene,x,word(player+2)+16,hp,page,boat,cham,colors))
        if n%150==0:
            gx.write_png(args.output/f'frame-{n}.png',video)
        if scene==4 and x<3040:
            if args.backtrack:
                if not leg and x>=928:
                    leg=1
                elif leg==1 and x<=320:
                    leg=2
            keys.add((n+1,gx.BUTTONS['left' if leg==1 else 'right']))
            if word(player+6):
                hold=buttons.pop(x,0)
                if x==1210: hold=6
                if x==2392: hold=18
                if args.backtrack and ((leg==0 and x==884) or (leg==1 and x in (852,466)) or
                                       (leg==2 and x in (350,884,1140,1404))):
                    hold=12
                keys.update((n+1+i,gx.BUTTONS['b']) for i in range(hold))
            if (x in (1226,2426) if 1180<=x<=1250 or 2380<=x<=2450 else n%(20 if args.pal and args.backtrack else 18)==0):
                keys.add((n+1,gx.BUTTONS['a']))
        if scene in (37,38) and not page and boat in (590,814,1070,1326,1582,1838,2030,2150):
            keys.update((n+j,gx.BUTTONS['b']) for j in range(1,13))
        if scene in (37,38) and 1<=page<=4 and colors>1:
            if n%35==0:
                gx.write_png(args.output/f'page-{page}-{byte(addr["choice"])}.png',video)
                seen.add(page)
                key='right' if page==4 and args.cham and not byte(addr['choice']) else 'a'
                keys.add((n+1,gx.BUTTONS[key]))
        elif scene in (37,38) and colors>1 and boat>=32 and (boat==2166 if 2124<=boat<=2180 else n%(20 if args.pal and args.backtrack else 18)==0):
            keys.add((n+1,gx.BUTTONS['a']))
    sys.argv=['forest','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','19000' if args.retry else '16000' if args.keep else '7000' if args.backtrack else '6400','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    if args.source:
        check_zone_stars(args.artifacts)
    print('Star masks',star_flags)
    if args.retry: assert retries
    if args.keep:
        forest,lake=star_flags[4],star_flags[37]
        shaft=star_flags[39 if args.cham else 6]
        assert forest[1] & (1<<14) and lake[1] & forest[1]==forest[1]
        assert lake[0] and lake[:2]==shaft[:2]
        assert shaft[2] & (1<<14) and shaft[3] & (1<<14)
        assert star_flags[20]==star_flags[9]==star_flags[40 if args.cham else 8]

    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,scene,x,feet,hp,page,boat,cham,colors')
    changes=[(r[0],r[1]) for i,r in enumerate(rows) if not i or r[1]!=rows[i-1][1]]
    print(changes,'peak',max(r[-1] for r in rows),'pages',seen)
    print('Loaded',sum(map(len,loaded.values())))
    if args.backtrack:
        assert leg==2 and all(any(l==1 for l,_ in loaded[i]) for i in range(5))
        assert all(r[4] for r in rows if r[1]==4 and 100<=r[2]<=3038)
    if args.keep:
        print('remaining',path[:2],pages)
        assert not path and pages=={1,2,3,5 if args.cham else 4,6,7}
        assert [c for _,c in changes]==[4,37,39 if args.cham else 6,40 if args.cham else 8,9,20,45,5]
        movie.finish()
        print('Tower',len(tower_ids),sorted(tower_frames),list(map(len,cycles_seen.values())),len(seed_samples))
        assert tower_ids==set(range(28)),tower_ids
        assert tower_frames=={42,43,44,46,47,48,*range(51,61)},tower_frames
        if args.source:
            assert all(cycles_seen[k]==set(range(len(v))) for k,v in tower_cycles.items())
            print('Guard strike',len(strikes))
            assert strikes==set(range(40)),strikes
            assert len(seed_samples)==88
            print('Tower damage',sorted(damage_seen),'bolt',len(flight_steps),'slide',len(slide_frames),'hit masks',sorted(slide_hits))
            assert flight_steps==set(range(48))
            assert slide_frames==set(range(1,18)) and slide_hits=={1}
            assert damage_seen==damage_expected
    elif args.resume:
        assert [c for _,c in changes]==[4,37,1,38 if args.cham else 37,39 if args.cham else 6]
        before=rows[changes[2][0]-2451]
        restored=next(r for r in rows if r[0]>changes[3][0] and r[3]==160 and not r[5] and r[1] in (37,38))
        assert abs(restored[6]-before[6])<=2 and before[4]==restored[4] and restored[7]==args.cham
    else:
        assert [c for _,c in changes]==[4,37,39 if args.cham else 6]
    assert len(hud_samples)>=2,hud_samples
    print('HUD',sorted(hud_samples))
    print('Forest',len(records),sorted(frames),len(jumps_seen))
    assert records==set(range(22)),records
    assert frames==set(range(54,57))|set(range(58,65)),frames
    if args.source:
        assert jumps_seen==set(range(32))
        print('Flight bearings',len(bearings))
        assert len({i for i,_,_ in bearings})==14
    print('Lake',sorted(sites),len(leaps))
    if not args.resume:
        assert sites=={640,864,1120,1376,1632,1888,2080}
        assert len(leaps)==48
    assert seen=={1,2,3,4}
    assert any(r[1]==4 and r[2]>=3038 and r[4] for r in rows)
    assert any(r[1] in (37,38) and r[6]>=2510 and r[7]==args.cham and r[4] for r in rows)
    assert max(r[-1] for r in rows)<=61


if __name__=='__main__':
    main()
