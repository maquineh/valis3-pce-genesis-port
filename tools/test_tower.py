"""Run the tower climb with controller input and verify every landing."""
import argparse
import ctypes
from pathlib import Path
import re
import sys
import numpy as np
import test_megacd_libretro as gx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument("--spikes",action="store_true")
    args=parser.parse_args()
    symbols=(args.artifacts/'build/tower.mmd.elf.sym').read_text()
    def address(name):
        return int(re.search(r'(?m)^([0-9a-f]+) [Bb] '+name+'$',symbols)[1],16)&65535
    player,cam,hp=map(address,('stage_player','camera_y','stage_combat'))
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
        if n in (2450,2550,2800,3100,3400,3700,3950,4100):
            gx.write_png(args.output/f'frame-{n}.png',image)
    events=['600:start:4','2250:start:4']
    events += [f'{2080+20*i}:left:4' for i in range(8)]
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
    n,x=2450,32
    expected=[]
    for start,end,duration,floor in jumps:
        if x!=start:
            events.append(f"{n}:{'left' if x>start else 'right'}:{abs(start-x)//2}")
            n+=abs(start-x)//2
        delay=2 if n==2490 else 0
        events.append(f"{n}:b:{22+delay}")
        if start!=end:
            events.append(f"{n}:{'left' if start>end else 'right'}:{abs(start-end)//2+delay}")
        n+=duration+delay
        expected.append((n-1,end,floor*16))
        n+=2
        if args.spikes and floor==52:
            events.extend([f"{n}:right:30", f"{n}:b:22"])
            break
        if floor==61:
            events.extend([f"{n}:right:9",f"{n+9}:left:9"])
            n+=18
        x=end
    events += [f'{t}:a:2' for t in range(2450,n,19)]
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
    if args.spikes:
        contacts=[r for r in rows if n<=r[0]<n+55 and r[3]>=800 and r[2]>=56]
        assert contacts and contacts[-1][6] < rows[n-2450][6], contacts
    else:
        assert rows[-1][-1]==25

if __name__=="__main__":
    main()
