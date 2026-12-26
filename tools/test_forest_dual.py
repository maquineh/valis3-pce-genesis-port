"""Compare two STG2B waves with a per-tick HuC6280 trace."""
import argparse
import csv
import numpy as np
import ctypes
from pathlib import Path
import sys

import test_megacd_libretro as gx


def main():
    parser=argparse.ArgumentParser()
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--reference',type=Path,required=True)
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage2b.mmd.elf.sym').read_text()
    addr={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
          if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    with args.reference.open() as f:
        expected={(case,int(t)):(int(hp),int(flash),int(slot)%255)
                  for case,t,hp,flash,slot in list(csv.reader(f))[1:]}
    cases=('flight','held','gap','pair')
    start=2454
    interval=20 if args.pal else 24
    ram=None
    rows=[]
    peaks=[]
    def byte(a):
        return ctypes.c_uint8.from_address(ram+(a^1))
    def word(a):
        return ctypes.c_uint16.from_address(ram+a)
    def clock(n):
        index,frame=divmod(n-start,80)
        t=frame-interval
        return cases[index],t,t+((t+1)//5 if args.pal else 0)

    def before(core,n):
        nonlocal ram
        if n==2350: ram=core.retro_get_memory_data(2)
        if n<start: return
        case,t,tick=clock(n)
        p=addr['stage_player']
        if t==-interval:
            ctypes.memset(ram+addr["waves"],0,16)
            byte(addr['campaign_items']+2).value=3
            byte(addr['campaign_items']+3).value=int(case=='held')
            byte(addr['blade_ticks']).value=67
        for i in range(8):
            a=addr['woodland']+16*i
            e=addr['enemies']+12*i
            if i>=2 or t<0:
                byte(a+9).value=byte(e+9).value=0
                continue
            if not t:
                ctypes.memset(ram+a,0,16)
                byte(a+9).value=3
                byte(e+8).value=60
                byte(e+9).value=1
                byte(e+11).value=byte(addr['last_wave']+i).value=0
            word(e).value=word(p).value+64
            word(e+2).value=word(p+2).value-20
        # The flight case uses unmodified shots throughout. Other cases
        # pin the centers after launch, preserving HP, flash and last slot.
        if case!='flight' and t>0:
            for j in range(2):
                w=addr['waves']+8*j
                away=(case in ('held','gap') and j==1) or (case=='gap' and tick in (5,11))
                word(w).value=word(p).value+72+40*away
                byte(w+4).value=0
                byte(w+5).value=40

    def after(n,video):
        if n<start: return
        case,t,tick=clock(n)
        w=addr['waves']
        if t<0:
            assert not byte(w+8+5).value
            if case=='held' and t==-interval//2:
                assert byte(addr['blade_ticks']).value==18
            return
        if tick>31: return
        if not t:
            assert (byte(w+6).value,byte(w+14).value)==(6,4)
            assert word(w).value-word(w+8).value==48
        if case=='flight':
            assert bool(byte(w+5).value)==(tick<15)
            assert bool(byte(w+13).value)==(tick<23)
            if t==6: gx.write_png(args.output/'two-waves.png',video)
        for i in range(2):
            e=addr['enemies']+12*i
            state=(byte(e+8).value,byte(e+11).value,byte(addr['last_wave']+i).value)
            assert state==expected[case,tick],(case,tick,i,state,expected[case,tick])
        width,height,pitch,fmt,raw=video
        assert fmt==2
        colors=np.count_nonzero(np.bincount(np.ndarray((height,width),'<u2',raw,strides=(pitch,2)).ravel()))
        counts=np.zeros((224,2),int)
        slot=0
        tiles=[]
        for _ in range(64):
            base=0xf900+slot*8
            y=(word(base).value&511)-128
            size=word(base+2).value
            bottom=y+8*(1+((size>>8)&3))
            if bottom>0 and y<224: counts[max(0,y):bottom]+=(1,8*(1+((size>>10)&3)))
            attr=word(base+4).value
            if 976<=attr&2047<988: tiles.append(attr)
            slot=size&127
            if not slot: break
        assert not slot
        if case=='flight' and tick<15: assert tiles==[0x6000+976,0x6000+984]*2
        peaks.append(counts.max(axis=0))
        rows.append((case,tick,*state,n,colors))

    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    for i,case in enumerate(cases):
        for delta in ([0,interval//2,interval] if case=='held' else [0,interval]):
            events.append(f'{start+80*i+delta}:a:1')
    sys.argv=['dual','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(start+80*len(cases)),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events: sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    with (args.output/'dual.csv').open('w',newline='') as f:
        csv.writer(f).writerows(rows)
    print(len(rows),'samples',max((r[-1],r[-2]) for r in rows),'line peaks',np.max(peaks,axis=0))
    assert max(r[-1] for r in rows)<=61 and np.all(np.max(peaks,axis=0)<=[16,256])

if __name__=='__main__':
    main()
