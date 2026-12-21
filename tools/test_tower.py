"""Run the tower climb with controller input and verify every landing."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def tower_route(second=False,spikes=False,initial_delay=0):
    events=[]
    # Takeoff X, landing X, flight frames, expected floor in 16px units.
    jumps = [
        (112, 184, 39, 152),
        (184, 184, 39, 147),
        (56, 52, 42, 143),
        (52, 52, 42, 139),
        (52, 52, 42, 135),
        (52, 52, 39, 130),
        (40, 20, 42, 126),
        (20, 40, 39, 121),
        (40, 36, 32, 115),
        (36, 36, 42, 111),
        (48, 120, 39, 106),
        (120, 100, 45, 103),
        (100, 100, 42, 99),
        (100, 100, 32, 93),
        (56, 52, 42, 89),
        (52, 52, 32, 83),
        (52, 52, 32, 77),
        (52, 72, 32, 71),
        (72, 72, 32, 65),
        (112, 184, 42, 61),
        # Move left during the ascent to clear the second ceiling bar
        # before invulnerability from the first one expires.
        (184, 144, 42, 57),
        (52, 52, 39, 52),
        (52, 52, 39, 47),
        (52, 52, 32, 41),
        (54, 120, 33, 35),
        (128, 200, 42, 31),
        # Climb through the opening between the two hanging bars.
        (200, 160, 45, 28),
        (164, 212, 39, 23),
        (212, 148, 39, 18),
        (148, 88, 32, 12),
        (118, 170, 39, 7),
    ]
    if second:
        jumps=[
            (32, 32, 39, 152),
            (32, 32, 39, 147),
            (32, 32, 39, 142),
            (32, 72, 32, 136),
            (72, 72, 39, 131),
            (72, 104, 32, 125),
            (104, 68, 32, 119),
            (56, 36, 32, 113),
            (36, 36, 42, 109),
            (36, 104, 39, 104),
            (104, 104, 42, 100),
            (104, 104, 42, 96),
            (104, 104, 42, 92),
            (104, 100, 42, 88),
            (100, 100, 32, 82),
            (100, 100, 32, 76),
            (88, 52, 32, 70),
            (52, 52, 39, 65),
            (40, 36, 32, 59),
            (36, 36, 39, 54),
            (36, 40, 32, 48),
            (40, 40, 32, 42),
            (64, 136, 45, 39),
            (136, 136, 32, 33),
            (120, 100, 32, 27),
            (100, 168, 45, 24),
            (168, 116, 32, 18),
            (88, 84, 50, 17),
            (84, 88, 32, 11),
            (88, 88, 42, 7),
        ]
    n,x=2450,32
    expected=[]
    for start,end,duration,floor in jumps:
        if not second and floor==52:
            # Slide under the low bar from the safe gap at x=108.
            events.extend([f'{n}:left:19',f'{n+18}:down:1',f'{n+18}:b:1'])
            n+=36
            x=54
        if x!=start:
            events.append(f"{n}:{'left' if x>start else 'right'}:{abs(start-x)//2}")
            n+=abs(start-x)//2
        delay=initial_delay if not expected else 0
        events.append(f"{n}:b:{22+delay}")
        if start!=end:
            events.append(f"{n}:{'left' if start>end else 'right'}:{abs(start-end)//2+delay}")
        n+=duration+delay
        expected.append((n-1,end,floor*16))
        n+=2
        if spikes and floor==52:
            n+=100
            events.extend([f"{n}:right:30", f"{n}:b:22"])
            break
        if floor==61:
            events.extend([f"{n}:right:6",f"{n+6}:left:6"])
            n+=12
        x=end
    events += [f'{t}:a:2' for t in range(2458 if second else 2450,n,19)]
    return events,n,expected


def check_flight(idx,route,room):
    from probe_castle_actors import call,write_work,write_u16,snapshot
    from probe_phase2 import capture
    e=capture((664,room,room,4))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=idx
    call(e,0x56d2)
    e.mem[0x103c3c]=0x60
    for t,(px,feet,x,y,frame,wait) in enumerate(route):
        write_u16(e,0x2568,0x2581,(px+room*256)*16)
        write_u16(e,0x2536,0x254f,feet*16)
        call(e,0x584d)
        obj=snapshot(e,9)
        ref=(obj['x_12_4_raw']-room*4096,obj['y_12_4_raw'],obj['current_frame'],e.read(0x251e+9))
        assert (x,y,frame,wait)==ref,(idx,t,(x,y,frame,wait),ref)


def check_shots(traces):
    from probe_castle_actors import call,write_work,write_u16
    from probe_phase2 import capture
    e=capture((664,0,0,4))
    slot=26
    def pos(addr):
        return e.read(addr+slot)+256*e.read(addr+slot+51)
    for trace in traces:
        x,y,angle,_,_=trace[0]
        assert angle in (4,12)
        write_u16(e,0x2dac+slot,0x2ddf+slot,x)
        write_u16(e,0x2e12+slot,0x2e45+slot,y)
        write_work(e,0x2ce0+slot,angle)
        write_work(e,0x2d13+slot,24)
        e.cpu.x=slot
        call(e,0x6295)
        for t,(x,y,angle,px,feet) in enumerate(trace[1:]):
            write_u16(e,0x2568,0x2581,px*16)
            write_u16(e,0x2536,0x254f,feet*16)
            write_work(e,0x2b15+slot,t)
            e.cpu.x=slot
            call(e,0x6572)
            ref=(pos(0x2dac),pos(0x2e12),e.read(0x2ce0+slot)&15)
            assert (x,y,angle)==ref,(t,(x,y,angle),ref)


def check_crawler(idx,route,room):
    from probe_phase2 import capture
    from probe_castle_actors import call,write_work,snapshot
    e=capture((664,room,room,4 if not room else 5))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=idx
    call(e,0x56d2)
    e.mem[0x103c3c]=0x60
    for t,actual in enumerate(route):
        call(e,0x584d)
        obj=snapshot(e,9)
        ref=(obj['x_12_4_raw']//8-512*room,obj['y_12_4_raw']//8,obj['current_frame'])
        assert actual==ref,(idx,t,actual,ref)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument("--spikes",action="store_true")
    parser.add_argument("--second",action="store_true")
    args=parser.parse_args()
    symbols=(args.artifacts/'build/tower.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_y','stage_combat'))
    ram=None
    rows=[]
    guards=[(40,2272),(200,864),(120,768)] if args.second else [(216,1776),(216,1040)]
    paths={k:[] for k in ((49,50) if args.second else (19,20,21))}
    age=address('crawl_age')
    seen=set()
    moving=set()
    base=address('enemies')
    flights={k:[] for k in ((47,48) if args.second else (13,14,28,29,32))}
    animation=address('fly_pose')
    delay=address('fly_wait')
    missiles=address('missiles')
    poses=address("shooter_pose")
    traces=[]
    active={}
    fired=set()
    frames=address('knight_frame')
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
        if rows[-1][-1]==(27 if args.second else 26) and not (args.spikes and rows[-1][0]>=spike_end):
            byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
            for i,k in enumerate(flights):
                e=base+12*(8+i)
                p=byte(animation+i)
                if byte(e+9) and (not flights[k] or p!=flights[k][-1][-1]):
                    if byte(delay+i)==29 and flights[k]:
                        continue
                    flights[k].append((word(player)+8,word(player+2)+16,word(e+4),word(e+6),
                                       82+int(p>6),byte(delay+i),p))
                    if len(flights[k])==52:
                        gx.write_png(args.output/f'flight-{k}.png',image)
            for i in range(2):
                e=base+12*(6+i)
                if byte(e+9) and not byte(e+11):
                    age_shot=(word(e+6)-1)%300
                    phase=age_shot if age_shot<60 else age_shot-60
                    expected_pose=(67 if phase<28 else 64)+(0,1,2,1)[phase%28//7]
                    assert byte(poses+i)==expected_pose
                    if age_shot==65:
                        gx.write_png(args.output/f'volley-{word(e+4)}.png',image)
                if byte(e+9) and word(e+6)==1:
                    k=word(e+4)
                    if k not in fired:
                        gx.write_png(args.output/f'shooter-{k}.png',image)
                    fired.add(k)
            for i in range(6):
                m=missiles+8*i
                if not byte(m+5):
                    active.pop(i,None)
                    continue
                t=word(m+6)
                if not t and i not in active:
                    active[i]=[]
                    traces.append(active[i])
                if i in active and t==len(active[i]):
                    active[i].append((word(m),word(m+2),byte(m+4),word(player)+8,word(player+2)+16))
            for i,k in enumerate(paths):
                e=base+12*(i+3)
                state=(word(e+4),word(e+6),(57,54,51,48)[byte(e+10)]+(byte(age+i)>>3))
                if not paths[k] and state[0]%32==16 and state[1]%32==0:
                    continue
                if not paths[k] or paths[k][-1]!=state:
                    paths[k].append(state)
                    if len(paths[k])==68:
                        gx.write_png(args.output/f'crawler-{k}.png',image)
            for i,(x,y) in enumerate(guards):
                e=base+12*i
                if not 48<=y-word(cam)<224:
                    continue
                assert (word(e+6),word(e+2)+16)==(x,y)
                pose=ctypes.c_uint8.from_address(ram+((frames+i)^1)).value
                assert 41<=pose<=47
                if word(e+4)!=2*x:
                    moving.add(i)
                if i not in seen and 64<=y-word(cam)<=180:
                    gx.write_png(args.output/f'guard-{i}.png',image)
                    seen.add(i)
        if n in (2450,2550,2800,3100,3400,3700,3950,4100):
            gx.write_png(args.output/f'frame-{n}.png',image)
    events=['600:start:4','2250:start:4']
    events += [f'{2080+20*i}:left:4' for i in range(8)]
    if args.second:
        events=['600:start:4','2250:start:4']+[f'{2060+18*i}:left:4' for i in range(10)]
    moves,n,expected=tower_route(args.second,args.spikes)
    spike_end=n+55
    events+=moves
    sys.argv=['tower','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(n+240),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'route.csv',rows,fmt='%d',delimiter=',',
               header='frame,colors,x,feet,grounded,camera,hp,scene')
    print("peak",max(r[1] for r in rows),"scenes",sorted({r[-1] for r in rows}))
    assert max(r[1] for r in rows)<=61
    print('shooters',fired,'shots',list(map(len,traces)))
    assert fired==set(range(5 if args.second else 3))
    assert len(traces)>=2*len(fired)
    check_shots(traces)
    print('flights',[(k,len(v)) for k,v in flights.items()])
    if not args.spikes:
        assert all(flights.values()), "missing tower flyer"
    for k,flight in flights.items():
        if flight:
            check_flight(k,[v[:-1] for v in flight],2 if args.second else 0)
    for t,x,feet in expected:
        row=rows[t-2450]
        assert row[2:5]==(x,feet,1), (row,(t,x,feet))
    for k,path in paths.items():
        print('crawler',k,len(path))
        assert len(path)>40
        check_crawler(k,path,2 if args.second else 0)
    print('guards in camera',seen,'moved',moving)
    if not args.spikes:
        assert len(seen)==len(guards)
    if not args.second:
        slide=[r for r in rows if r[3]==912 and r[4] and 54<=r[2]<=108]
        assert [r[2] for r in slide]==list(range(108,53,-3)), slide
        assert len({r[6] for r in slide})==1, slide
    if args.spikes:
        contacts=[r for r in rows if n<=r[0]<n+55 and r[3]>=752 and r[2]>=56]
        assert contacts and contacts[-1][6] < rows[n-2450][6], contacts
    else:
        assert rows[-1][-1]==(28 if args.second else 25)

if __name__=="__main__":
    main()
