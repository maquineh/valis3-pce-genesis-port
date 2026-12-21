"""Run the tower climb with controller input and verify every landing."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def tower_route(second=False,spikes=False,initial_delay=2):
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
        (184, 184, 42, 57),
        (56, 52, 39, 52),
        (52, 52, 39, 47),
        (52, 52, 32, 41),
        (54, 120, 33, 35),
        (128, 200, 42, 31),
        (200, 164, 45, 28),
        (164, 184, 39, 23),
        (184, 118, 33, 17),
        (118, 170, 32, 11),
        (170, 170, 42, 7),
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
            events.extend([f"{n}:right:30", f"{n}:b:22"])
            break
        if floor==61:
            events.extend([f"{n}:right:9",f"{n+9}:left:9"])
            n+=18
        x=end
    events += [f'{t}:a:2' for t in range(2458 if second else 2450,n,19)]
    return events,n,expected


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
        if rows[-1][-1]==(27 if args.second else 26):
            byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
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
    if args.spikes:
        contacts=[r for r in rows if n<=r[0]<n+55 and r[3]>=800 and r[2]>=56]
        assert contacts and contacts[-1][6] < rows[n-2450][6], contacts
    else:
        assert rows[-1][-1]==(28 if args.second else 25)

if __name__=="__main__":
    main()
