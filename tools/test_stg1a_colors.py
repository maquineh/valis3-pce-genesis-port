"""Count visible RGB565 values on every GX frame of Stage 1.

Run --route full for the continuous street-to-rescue path. Run spells and
boss for extra party coverage. The scripted routes provide MP and a spell
in emulated RAM, then use controller inputs for movement and casting.
The count includes the HUD and excludes video pitch padding.
"""
import argparse
import ctypes as ct
import json
from pathlib import Path
import sys

import numpy as np
import test_megacd_libretro as retro
from stg1a_roof_route import approach


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('core','cue','artifacts','system','output'):
        p.add_argument('--'+arg, type=Path, required=True)
    p.add_argument('--pal',action='store_true')
    p.add_argument('--route',choices=['city','roof','spells','boss','full'],required=True)
    args=p.parse_args()
    pal=args.pal
    route=args.route
    out=args.output
    sym={v[2]:int(v[0],16)&65535 for line in
         (args.artifacts/'build/stage1a.mmd.elf.sym').read_text().splitlines()
         if len(v:=line.split())==3 and v[1]=='b'}
    start=3891 if pal else 4161
    if route=='full':
        start=7037 if pal else 7654
    def at(n):
        return start+round((n-4161)*(5/6 if pal else 1))
    events=['600:start:4']
    def press(n,key,length=1):
        events.append(f'{at(n)}:{key}:{max(1,at(n+length)-at(n))}')
    if route=='city':
        events+=['2325:start:4','2920:start:4','3280:right:810']
        end=8200
    else:
        if route=='full':
            events+=['2325:start:4','2920:start:4','3280:right:810']
        else:
            events+=['2230:left:4','2255:left:4','2280:left:4','2325:start:4',
                 '2540:right:1260' if pal else '2540:right:1550',
                 '2790:up:400','2580:a:1','2600:b:10']
        if route=='spells':
            for t in (4630,5050):
                press(t,'a',3)
                press(t,'y',3)
            for t in (4270,4800,5220):
                press(t,'up')
                press(t,'a')
            end=at(5590)
        else:
            for event in approach()[4:]:
                n,key,length=event.split(':')
                press(int(n),key,int(length))
            events.append(f'{start-40}:right:{at(5463)-start+40}')
            press(5472,'down',2000)
            if route=='boss':
                for t in (5475,5910):
                    press(t,'a',3)
                    press(t,'y',3)
                casts=(5660,6100,6400,6700)
            else:
                casts=(5481,5710,5940,6170,6400,6630,6860)
            for t in casts:
                press(t,'up')
                press(t,'a')
            end=at(8500)
    ram=None
    counts={}
    rows=[]
    violations=[]
    def word(name,offset=0):
        return ct.c_uint16.from_address(ram+sym[name]+offset).value
    def byte(name):
        return ct.c_uint8.from_address(ram+(sym[name]^1)).value
    def before(core,n):
        nonlocal ram
        if n==2300:
            ram=core.retro_get_memory_data(2)
        # Refill the spell inventory once for controlled spell coverage.
        if route!='city' and n==at(4230):
            ct.c_uint8.from_address(ram+0xf502).value=24
            ct.c_uint8.from_address(ram+0xf507).value=7
    snapshots=set(range(at(4340),at(4430)+1)) if route=='roof' else set()
    def after(n,image):
        if not ram or not image:
            return
        scene=ct.c_uint8.from_address(ram+0xf501).value
        if n in snapshots:
            retro.write_png(out/f"sample-{n}.png",image)
        if scene not in (2,11):
            return
        w,h,pitch,fmt,raw=image
        assert fmt==2
        pixels=np.ndarray((h,w),dtype='<u2',buffer=raw,strides=(pitch,2))
        colors=int(np.count_nonzero(np.bincount(pixels.ravel())))
        phase='street' if scene==2 else 'meeting'
        actor=-1
        magic=0
        hp=-1
        if scene==11:
            if word('stage1a_room2_script_tick'):
                phase='fall'
            if w==320 and word('stage1a_room2_script_tick')==1027:
                phase='roof'
                actor=byte('hero')
                hp=word('roof_boss',6)
                if word('roof_arena'):
                    phase='boss'
                if word('roof_clear'):
                    phase='rescue'
                magic=byte('fire_age') or byte('cast_frame')
        rows.append((n,phase,colors,actor,magic,hp))
        if colors>61:
            violations.append(n)
            if len(violations)<=3:
                retro.write_png(out/f'excess-{n}.png',image)
        for key in [phase]+([f'{phase}-spell-{actor}'] if magic else []):
            rec=counts.setdefault(key,[0,0,0])
            rec[0]+=1
            if colors>rec[1]:
                rec[1:]=[colors,n]
                retro.write_png(out/f'{key}.png',image)
    sys.argv=['audit','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(out),'--script-only',
              '--expect-video','pal' if pal else 'ntsc','--frames',str(end),'--no-audio-file']
    for event in events:
        sys.argv.extend(['--event',event])
    retro.main(before_frame=before,after_frame=after)
    (out/'frames.csv').write_text('frame,phase,colors,actor,magic,boss_hp\n'+
        ''.join(','.join(map(str,row))+'\n' for row in rows))
    (out/'counts.json').write_text(json.dumps(counts,indent=2))
    print(counts,'excess',len(violations))
    required={'full':['street','meeting','fall','roof','boss','boss-spell-0','rescue'],
              'city':['street','meeting','fall','roof'],
              'spells':['roof-spell-0','roof-spell-1','roof-spell-2'],
              'roof':['roof','boss','boss-spell-0','rescue'],
              'boss':['boss-spell-1','boss-spell-2']}
    for key in required[route]:
        assert key in counts and counts[key][0]>30, ('missing coverage',key)
    assert rows and not violations
    assert len(rows)==rows[-1][0]-rows[0][0]+1, 'gap in Stage 1 frame coverage'
    if route=='full':
        # Exclude blank frames while loading the next story module.
        visible=sum(phase=='rescue' and colors>1 for _,phase,colors,*_ in rows)
        seconds=visible/(49.701 if pal else 59.923)
        assert abs(seconds-13.0)<0.08, ('rescue duration',visible,seconds)
        assert rows[-1][1]=='rescue' and rows[-1][0]<end-1, 'incomplete rescue'


if __name__=='__main__':
    main()
