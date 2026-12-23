"""Run the coast-to-waterfall route with real inputs, including the upper exit."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def check_ascent_stars(artifacts):
    import struct
    from pack_phase4 import ROOT,read_mode1_user_sectors
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),344,40)
    for module,offset,count in [('stage2',0,17),('stage2a2',512,14)]:
        records=[]
        for i in range(60,92):
            y=block[0x924+i]*16+8
            x=block[0x980+i]*16+8
            kind=block[0x9dc+i]
            if kind and (y>=512)==bool(offset):
                records.append(struct.pack('>HHBBBx',x,y-offset,kind,0,1))
        assert len(records)==count
        assert b''.join(records) in (artifacts/f'build/{module}.mmd.elf').read_bytes()
        print(module,'stars',len(records))


def scorpion_reference():
    """Run a close target through the resident STG2A $84CE handler."""
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16,snapshot
    e=capture((344,0,1,0))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.mem[0x103c3c]=0x60
    for addr,value in [(0xd0,3),(0xd2,0),(0xd3,0x1c),(0xd6,0),(0xd7,0x15)]:
        write_work(e,0x2000+addr,value)
    e.cpu.x=9
    call(e,0x55a4)
    write_u16(e,0x2568,0x2581,424*16)
    write_u16(e,0x2536,0x254f,336*16)
    poses=[]
    for i in range(72):
        write_work(e,0x22d0,i)
        call(e,0x584d)
        poses.append(snapshot(e,10)['current_frame']-51)
    assert poses[:36]==poses[36:]
    return poses[:36]


PLANT_RECORDS=(28,32,33,35,36,38,40,41,42,43,44)


def check_plant_limits(artifacts):
    """Measure both $5AE0 support tests and verify the compiled patrol table."""
    import struct
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16
    e=capture((344,1,0,10))
    table=bytearray()
    for record in PLANT_RECORDS:
        x=e.read(0xa980+record)*16+8
        y=(e.read(0xa924+record)+1)*16
        def height(q):
            if record!=32:
                return y*16
            return 2464*16 if q<384 else 2512*16-2*q-1
        limits=[]
        for direction in (-1,1):
            q=x*4
            # The initial actor can be inside a cell without support on
            # one side. Begin the outward sweep one cell farther in.
            q-=direction*64
            while 0<=q<1024:
                write_u16(e,0x2569+9,0x2582+9,q*4)
                write_u16(e,0x2537+9,0x2550+9,height(q))
                write_work(e,0x24ba+9,(direction*4)&255)
                e.cpu.x=9
                call(e,0x5ae0)
                if not e.read(0x20d0)&224:
                    break
                q+=direction
            limits.append(q)
        table.extend(struct.pack('>4H',x,round(height(x*4)/16)-512,*limits))
    elf=(artifacts/'build/stage2a2.mmd.elf').read_bytes()
    assert table in elf,list(struct.iter_unpack('>4H',table))
    print('Directional plant limits',len(PLANT_RECORDS)*2)


def check_plants(traces,coast=False):
    """Feed each first patrol the player positions observed in Genesis Plus GX."""
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16,snapshot
    print('Plant patrols',list(map(len,traces)))
    records=(14,18,21,22,26) if coast else PLANT_RECORDS
    for record,trace in zip(records,traces):
        assert trace,record
        offset=0 if coast else 512
        page=(trace[0][2]+offset)//256
        e=capture((344,0 if coast else 1,int(trace[0][1])//256 if coast else 0,page))
        e.mem[0x103c3c]=0x60
        for j in range(24):
            write_work(e,0x23d9+j,0)
        e.cpu.x=9
        e.cpu.y=record
        call(e,0x56d2)
        for t,(px,x,y,pose) in enumerate(trace):
            write_u16(e,0x2568,0x2581,px*16)
            write_work(e,0x22d0,t&255)
            call(e,0x584d)
            a=snapshot(e,9)
            expected=(a['x_pixels'],int(a['y_pixels'])-offset,a['current_frame'])
            actual=(x,y,(58,59,60,62,63,64)[pose])
            assert actual==expected,(record,t,actual,expected)


def check_seeds(samples):
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16,snapshot
    e=capture((344,1,0,11))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=28
    call(e,0x56d2)
    write_u16(e,0x2536,0x254f,2848*16)
    count=0
    for age in range(1,391):
        target=samples.get(age,(88,))[0]
        write_u16(e,0x2568,0x2581,target*16)
        write_work(e,0x22d0,(age-1)&255)
        call(e,0x584d)
        if age not in samples:
            assert age<10,age
            continue
        _,x,pose,parts=samples[age]
        a=snapshot(e,9)
        assert (x,(58,59,60,62,63,64)[pose])==(a['x_pixels'],a['current_frame']),(age,x,pose,a['x_pixels'],a['current_frame'])
        if age>=249:
            assert len(parts)==4,(age,parts)
            for i,shot in enumerate(parts):
                b=snapshot(e,10+i)
                expected=(b['x_pixels'],b['y_pixels'],b['current_frame'])
                assert shot==expected,(age,i,shot,expected)
                count+=1
    print('Seed samples',count)
    assert count==568


def check_patrols(observed):
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16,snapshot
    sites={12:(2,1),16:(7,0),20:(8,1),24:(10,0),30:(0,10),34:(0,7),39:(0,4)}
    assert observed.keys()==sites.keys(),observed.keys()
    for record,(x,y) in sites.items():
        e=capture((344,int(record>=28),x,y))
        for i in range(24):
            write_work(e,0x23d9+i,0)
        e.mem[0x103c3c]=0x60
        e.cpu.x=9
        e.cpu.y=record
        call(e,0x56d2)
        actor=snapshot(e,9)
        start=int(actor['x_pixels'])
        # The vertical camera may expose a scorpion already on its ledge.
        samples=observed[record]
        assert samples[0][0]==start and samples[0][1]==12,(record,samples[0])
        assert len(samples)>=12,(record,len(samples))
        for t,(_,_,qx,target) in enumerate(samples[:12]):
            write_u16(e,0x2568,0x2581,target*16)
            write_work(e,0x22d0,t)
            call(e,0x584d)
            ref=int(snapshot(e,9)['x_pixels']*4)
            assert qx==ref,(record,t,qx,ref,target)
    print('Scorpion records',sorted(observed))


def check_jumpers(attempts):
    traces=attempts[-1]
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,write_u16,snapshot
    print('Waterfall encounters',list(map(len,traces)))
    assert all(any(chain[i] for chain in attempts) for i in range(14))
    e=capture((344,1,0,10))
    e.mem[0x103c3c]=0x60
    for i in range(24):
        write_work(e,0x23d9+i,0)
    leaps=0
    for record,trace in (pair for chain in attempts for pair in enumerate(chain,46)):
        if not trace:
            continue
        e.cpu.x=9
        e.cpu.y=record
        call(e,0x56d2)
        for t,(px,py,x,y,frame) in enumerate(trace):
            write_u16(e,0x2568,0x2581,(px+8)*16)
            write_u16(e,0x2536,0x254f,(py+512)*16)
            write_work(e,0x22d0,t&255)
            call(e,0x584d)
            a=snapshot(e,9)
            expected=((a['x_pixels']+2048)%4096-2048,a['y_pixels']-512,a['current_frame'])
            assert (x,y,frame)==expected,(record,t,trace[max(0,t-2):t+3],expected)
            leaps+=int(frame<45)
    print('Jump frames',leaps)
    assert leaps>0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--lower',action='store_true')
    parser.add_argument('--soldier',action='store_true')
    parser.add_argument('--coast-resume',action='store_true')
    coast_save=None
    coast_restored=False
    parser.add_argument('--pickup',action='store_true')
    parser.add_argument('--source',action='store_true')
    parser.add_argument('--storm',action='store_true')
    parser.add_argument('--plants',action='store_true')
    args=parser.parse_args()
    attempts=[[[] for _ in range(14)]]
    plant_samples={}
    plant_traces=[[] for _ in PLANT_RECORDS]
    rest=0
    pause=0
    storm_samples=[{} for _ in range(6)]
    reference=scorpion_reference() if args.source else []
    strikes={3:set(),7:set()}
    recovery=0
    detour=0
    saved=None
    restored=False
    symbols=(args.artifacts/'build/stage2a2.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_y','stage_combat'))
    actor={7:(address('sting_tick'),address('pose'))}
    bugs={7:(address('section'),address('scorpion_home'),address('scorpion_x4'),address('stage_enemies')+12)}
    patrols={}
    falls_phase,falls_frame,falls_enemy=map(address,('storm_tick','storm_frame','stage_enemies'))
    falls_samples=[{},{}]
    waits=[0,0]
    state,phase_jump=map(address,('jump_state','jump_phase'))
    plant_age,plant_pose,seeds=map(address,('plant_age','plant_pose','seeds'))
    drops=address('drop_ticks')
    fx=address('pickup_fx')
    observations=[]
    symbols=(args.artifacts/'build/stage2.mmd.elf.sym').read_text()
    phase,frame,enemy=map(address,('storm_pos','storm_frame','stage_enemies'))
    coast_age,coast_pose=map(address,('plant_age','plant_pose'))
    coast_plants=[[] for _ in range(5)]
    coast,health=map(address,('stage_player','stage_combat'))
    coast_drop,coast_fx=map(address,('drop_ticks','pickup_fx'))
    visit=[]
    dialogue={}
    if args.soldier:
        spoken=address('lower_spoken')
    bugs[3]=(address('coast_band'),address('scorpion_home'),address('scorpion_x4'),enemy)
    actor[3]=(address('sting_tick'),address('scorpion_pose'))
    plan=[(280,29),(540,20),(748,16),(980,11),(1090,9),(1170,9),(1252,29),
          (1456,16),(1740,22),(1948,29),(2110,15),(2230,14),(2310,0),(2400,17),(2560,16),(2720,29)]
    if args.soldier:
        plan=plan[:13]
    jumps=plan.copy()
    fall=7
    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    # Target a grass ledge on each jump. Wait for real landings after damage.
    route=[(112,2400),(64,2256),(96,2176),(168,2080),(80,1952),
           (146,1824),(64,1712),(80,1632),(120,1520),(120,1440),
           (100,1360),(182,1216),(192,1088),(112,966),(72,864),
           (152,736),(96,640),(96,544),(96,448),(60,336),(60,256),(88,176)]
    initial=route.copy()
    target=80
    hold=0
    ram=None
    rows=[]
    def before(core,n):
        nonlocal ram
        if n==2400:
            ram=core.retro_get_memory_data(2)
    def after(n,image):
        nonlocal pause,rest
        nonlocal target,hold,saved,restored,detour,coast_save,coast_restored,recovery
        if n<2450:
            return
        w,h,pitch,fmt,raw=image
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        colors=np.count_nonzero(np.bincount(pixels.ravel()))
        word=lambda i: ctypes.c_uint16.from_address(ram+i).value
        rows.append((n,colors,word(player),word(player+2)+16+word(cam),word(player+6),
                     word(cam),ctypes.c_uint8.from_address(ram+(hp^1)).value))
        scene=ctypes.c_uint8.from_address(ram+(0xf500^1)).value
        rows[-1]+= (scene,)
        if reference and scene in actor and colors>10 and (scene==3 or (word(player)<=240 and word(cam)<=2336 and word(player+6)<=1)):
            tick,pose=(ctypes.c_uint8.from_address(ram+(a^1)).value for a in actor[scene])
            band,home,qx,bug=bugs[scene]
            read=lambda addr:ctypes.c_uint8.from_address(ram+(addr^1)).value
            record=({0:12,1:16,2:20,3:24} if scene==3 else {1:39,2:34,4:30}).get(read(band))
            if record and read(bug+9)==1 and (scene==3 and -192<=word(coast)-word(home)//4<192 or scene==7 and 24<=word(bug+2)<232):
                patrols.setdefault(record,[]).append((word(home)//4+8,read(bug+8),word(qx)+32,word(coast if scene==3 else player)+8))
            if tick:
                assert 1<=tick<=35 and pose==reference[tick-1],(scene,n,tick,pose)
                strikes[scene].add(tick)
        if n%100==0:
            gx.write_png(args.output/f'frame-{n}.png',image)
        if scene==3 and n>=2500:
            x=word(coast)
            feet=word(coast+2)+16
            if 392<=x<=488 and feet==336 and word(coast+6) and not getattr(after,'skipped',False):
                after.skipped=True
                keys.add((n+2,gx.BUTTONS['start']))
            rows[-1]=(n,colors,x,feet,word(coast+6),0,ctypes.c_uint8.from_address(ram+(health^1)).value,scene)
            if args.plants and colors>10:
                read=lambda addr:ctypes.c_uint8.from_address(ram+(addr^1)).value
                for i,path in enumerate(coast_plants):
                    base=enemy+12*(7+i)
                    age=word(coast_age+2*i)
                    if read(base+9)==1 and age==len(path)+1 and age<=240:
                        path.append((x+8,word(base+4)/4,word(base+2)+16,read(coast_pose+i)))
            if args.storm and colors>10:
                for i,samples in enumerate(storm_samples):
                    base=enemy+12*(i+1)
                    if ctypes.c_uint8.from_address(ram+((base+9)^1)).value!=1:
                        continue
                    t=word(phase+2*i)
                    if 1<=t<=240:
                        pose=ctypes.c_uint8.from_address(ram+((frame+i)^1)).value
                        samples.setdefault(t,(word(base)+8,ctypes.c_int16(word(base+2)).value+120,68+pose))
                        if i==0 and t in (181,183,185):
                            gx.write_png(args.output/f'bolt-{t}.png',image)
                if 932<=x<940 and pause<152:
                    pause+=1
                    return
            if args.coast_resume and not coast_save and x>=1550 and feet==144 and word(coast+6):
                coast_save=rows[-1]
                for delay,key in [(1,'start'),(341,'down'),(361,'start')]:
                    keys.update((n+delay+i,gx.BUTTONS[key]) for i in range(4))
                return
            if coast_save and not coast_restored:
                if n<coast_save[0]+390 or colors<10 or not word(coast+6):
                    return
                assert (x,feet,rows[-1][6])==(coast_save[2],coast_save[3],coast_save[6]),(coast_save,rows[-1])
                coast_restored=True
            if x<100:
                jumps[:]=plan
                detour=0
            if args.soldier and (x>=2510 or detour):
                read8=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
                visit.append((n,x,feet,word(coast+6),read8(coast_drop+8),
                              read8(coast_fx),read8(health)))
                if not detour and feet==320 and word(coast+6):
                    detour=1
                    dialogue['start']=n
                    for delay in (30,60):
                        keys.add((n+delay,gx.BUTTONS['a']))
                elapsed=n-dialogue.get('start',n)
                if elapsed in (20,50):
                    assert not read8(spoken)
                    dialogue[elapsed]=pixels[48:128].tobytes()
                    gx.write_png(args.output/f'soldier-{elapsed}.png',image)
                if elapsed==80:
                    assert read8(spoken) and dialogue[20]!=dialogue[50]
                if not detour:
                    return
                if detour==1 and feet>325:
                    detour=2
                if detour==2 and feet==384 and word(coast+6):
                    detour=3
                    keys.add((n+1,gx.BUTTONS['a']))
                if detour==1:
                    keys.add((n+1,gx.BUTTONS['right']))
                elif x>2544:
                    keys.add((n+1,gx.BUTTONS['left']))
                if detour==3 and read8(coast_fx):
                    detour=4
                    keys.update((n+16+i,gx.BUTTONS['b']) for i in range(18))
                return
            if args.lower and x>=1948 and detour<2:
                if not detour:
                    if feet==368 and word(coast+6):
                        detour=1
                        keys.update((n+1+i,gx.BUTTONS['b']) for i in range(29))
                    elif x<2020:
                        keys.add((n+1,gx.BUTTONS['right']))
                if detour==1:
                    if x>1960:
                        keys.add((n+1,gx.BUTTONS['left']))
                    if feet==256 and word(coast+6):
                        detour=2
                return
            keys.add((n+1,gx.BUTTONS['right']))
            if jumps and x>=jumps[0][0] and word(coast+6):
                _,duration=jumps.pop(0)
                if not duration:
                    keys.add((n+1,gx.BUTTONS['down']))
                keys.update((n+1+i,gx.BUTTONS['b']) for i in range(duration or 1))
            if n%18==0:
                keys.add((n+1,gx.BUTTONS['a']))
        if n<3100 or scene!=fall or colors<10:
            return
        _,_,x,feet,ground,_,_,_=rows[-1]
        if args.source and not args.resume and not args.coast_resume:
            read=lambda addr:ctypes.c_uint8.from_address(ram+(addr^1)).value
            if feet==2496 and rows[-2][6]==0 and rows[-1][6]==24 and any(attempts[-1]):
                attempts.append([[] for _ in range(14)])
            for i,trace in enumerate(attempts[-1]):
                base=falls_enemy+12*(14+i)
                mode=read(state+i)
                if mode not in (1,2) or read(base+9)!=1:
                    continue
                phase_id=read(phase_jump+i)
                sprite=(43+int(phase_id>=3)) if mode==2 else (45+int(phase_id>=8))
                sx=ctypes.c_int16(word(base+4)).value/16
                sy=ctypes.c_int16(word(base+2)).value+word(cam)+16+word(base+6)%16/16
                # The hit counter is decremented after movement. Keep the
                # impact tick, skip only updates frozen at the same world position.
                if trace and trace[-1][2:4]==(sx,sy):
                    assert trace[-1][4]==sprite
                    continue
                trace.append((x,feet,sx,sy,sprite))
        if args.storm:
            read=lambda addr:ctypes.c_uint8.from_address(ram+(addr^1)).value
            for i,samples in enumerate(falls_samples):
                base=falls_enemy+12*(12+i)
                if read(base+9)!=1:
                    continue
                t=read(falls_phase+i) or 240
                y=ctypes.c_int16(word(base+2)).value+word(cam)+632
                samples.setdefault(t,(word(base)+8,y,68+read(falls_frame+i)))
                if t==184:
                    gx.write_png(args.output/f'falls-storm-{i}.png',image)
            if ground and feet in (1952,1088):
                i=int(feet==1088)
                if waits[i]<180:
                    waits[i]+=1
                    return
        if args.plants:
            read=lambda addr:ctypes.c_uint8.from_address(ram+(addr^1)).value
            for i,path in enumerate(plant_traces):
                base=falls_enemy+12*(i+1 if i else 0)
                age=word(plant_age+2*i)
                if read(base+9)==1 and age==len(path)+1 and age<=240:
                    y=ctypes.c_int16(word(base+2)).value+word(cam)+16
                    path.append((x+8,word(base+4)/4,y,read(plant_pose+i)))
            age=word(plant_age)
            if 286 in plant_samples and age<104:
                age+=287
            if 1<=age<=390 and age not in plant_samples:
                base=bugs[7][-1]-12
                parts=[(word(b)/4,word(b+2)/2+512,65+int(read(b+9)>=6))
                       for b in range(seeds,seeds+40,10) if read(b+8)]
                plant_samples[age]=(x+8,word(base+4)/4,read(plant_pose),parts)
                if age in (249,264,279,365,390):
                    gx.write_png(args.output/f'seeds-{age}.png',image)
            if ground and feet==2256 and rest<355:
                rest+=1
                return
        if args.resume and not saved and ground and feet==2080:
            saved=rows[-1]
            for delay,key in [(1,'start'),(341,'down'),(361,'start')]:
                keys.update((n+delay+i,gx.BUTTONS[key]) for i in range(4))
            return
        if saved and not restored:
            if n<saved[0]+390 or colors<10 or not ground:
                return
            assert (x,feet,rows[-1][6])==(saved[2],saved[3],saved[6]),(saved,rows[-1])
            restored=True
        if args.pickup and ground and feet==1520 and len(observations)<32:
            byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
            observations.append((n,x,byte(drops+4),byte(fx),rows[-1][6]))
            if 22<=len(observations)<29:
                keys.add((n+1,gx.BUTTONS['right']))
            if len(observations) in (1,18):
                keys.add((n+1,gx.BUTTONS['a']))
            return
        if ground and feet==1440 and recovery<24:
            if recovery in (0,18):
                keys.add((n+1,gx.BUTTONS['a']))
            recovery+=1
            return
        if ground and feet==2496:
            recovery=0
            route[:]=initial
        if ground:
            while route and feet<=route[0][1]+6:
                route.pop(0)
            if not route:
                target=240
                if x==88 and feet==176:
                    hold=20
                    keys.add((n+1,gx.BUTTONS['b']))
            else:
                target=route[0][0]-8
                hold=34
        if x!=target:
            keys.add((n+1,gx.BUTTONS['left' if x>target else 'right']))
        if hold:
            keys.add((n+1,gx.BUTTONS['b']))
            hold-=1
        # Keep the first plant alive until the seed volley has been recorded.
        if n%16==0 and (not args.plants or rest>=355):
            keys.add((n+1,gx.BUTTONS['a']))
    events=['600:start:4','2100:right:4','2250:start:4','2450:right:50']
    sys.argv=['waterfall','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','4080' if args.soldier else '7900','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene')
    stage=[r for r in rows if r[0]>=3100 and r[7]==fall and r[3]<=2549 and r[4]<=1]
    # The BIOS publishes the scene ID before it has copied the module into RAM.
    coast_rows=[r for r in rows if r[7]==3 and r[0]>=2500 and r[1]>10 and r[4]==1]
    if args.soldier:
        check_ascent_stars(args.artifacts)
        np.savetxt(args.output/'soldier.csv',visit,fmt='%d',delimiter=',',
                   header='frame,x,feet,ground,drop,fx,hp')
        assert any(y==320 and g for _,x,y,g,*_ in visit if 2540<=x<=2560)
        assert any(y==384 and g and x<2552 for _,x,y,g,*_ in visit)
        assert any(y==384 and g and drop and not fx for _,x,y,g,drop,fx,hp in visit)
        assert detour==4 and visit[-1][2:4]==(320,1),visit[-1:]
        assert visit[-1][-1]==min(24,visit[0][-1]+4)
        peak=max(r[1] for r in rows)
        assert peak<=61
        print('soldier, heal, return',visit[0],visit[-1],'peak',peak)
        return
    if args.source or args.pickup:
        check_ascent_stars(args.artifacts)
    if args.pickup:
        print('box',observations[:4],observations[22:27])
        assert any(x<115 and remaining and not spark for _,x,remaining,spark,_ in observations)
        hit=next(i for i,(_,x,_,spark,_) in enumerate(observations) if x>=115 and spark==16)
        assert hit>0 and observations[hit][4]==min(24,observations[hit-1][4]+4)
    if args.plants:
        check_plant_limits(args.artifacts)
        check_plants(coast_plants,True)
        check_plants(plant_traces)
        check_seeds(plant_samples)
    if args.storm:
        from pack_coast_storm import SITES,FALLS,patrol
        from itertools import islice
        print('Falls storm samples',list(map(len,falls_samples)))
        for site,samples in zip(FALLS,falls_samples):
            assert len(samples)==240
            for t,(x,y,pose) in enumerate(islice(patrol(*site),240),1):
                assert samples[t]==(int(x),int(y),pose),(site,t,samples[t],x,y,pose)
        print('Storm samples',list(map(len,storm_samples)))
        for site,samples in zip(SITES,storm_samples):
            assert samples,site
            for t,(x,y,pose) in enumerate(islice(patrol(*site),max(samples)),1):
                if t in samples:
                    assert samples[t]==(int(x),int(y),pose),(site,t,samples[t],x,y,pose)
        assert set(range(1,241))<=storm_samples[0].keys()
    if reference:
        if not args.resume and not args.coast_resume:
            check_jumpers(attempts)
        check_patrols(patrols)
        print('Scorpion ticks',list(map(len,strikes.values())))
        assert all(seen==set(range(1,36)) for seen in strikes.values()),strikes
    print('coast',max(r[2] for r in coast_rows),jumps[:1])
    assert any(3020<=r[2]<=3056 and r[3]==192 for r in coast_rows)
    if args.coast_resume:
        assert coast_restored and any(r[7]==1 and r[0]>coast_save[0] for r in rows)
    assert stage and not jumps
    if args.lower:
        assert detour==2
    print('peak',max(r[1] for r in rows),'last',stage[-1],'next',route[:1],
          'landings',sorted({r[3] for r in stage if r[4]}))
    assert max(r[1] for r in rows)<=61
    if args.resume:
        assert restored and any(r[7]==1 and r[0]>saved[0] for r in rows)
    assert any(r[3]==192 and r[5]==32 and r[2]>=220 for r in stage)
    assert not route and stage[-1][6]>0
    assert any(r[7]==4 and r[0]>stage[-1][0] for r in rows)


if __name__=='__main__':
    main()
