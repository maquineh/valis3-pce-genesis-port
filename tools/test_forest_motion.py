"""Compare free STG2B enemy motion with a per-tick HuC6280 trace."""
import argparse
import csv, struct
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
        expected={(int(r['level']),int(r['record']),int(r['tick'])):
                  tuple(int(r[k]) for k in ('dx16','dy16','pose','hp','flash')) for r in csv.DictReader(f)}
    records=list(struct.iter_unpack(">HBBBB",Path("game/res/gfx/forest_actors.bin").read_bytes()[5632:5764]))
    cases=[(level,k,i) for level in (2,3) for i,(_,_,k,*_) in enumerate(records,12)]
    start=2490
    ram=None
    rows=[]
    peaks=[]
    def byte(a): return ctypes.c_uint8.from_address(ram+(a^1))
    def word(a): return ctypes.c_uint16.from_address(ram+a)
    def before(core,n):
        nonlocal ram,origin
        if n==2350: ram=core.retro_get_memory_data(2)
        if n<start-40: return
        index,t=divmod(n-start+40,100)
        level,k,i=cases[index]
        t-=40
        if t==-40:
            ctypes.memset(ram+addr['enemies'],0,96)
            ctypes.memset(ram+addr['woodland'],0,128)
        x,y=records[i-12][:2]
        # Match the isolated PCE fixture. Cancel gravity on Yuko only.
        p=addr['stage_player']
        word(addr['camera_x']).value=min(x-180,2816)
        word(p).value=x-(44 if k==3 else 60)
        word(p+2).value=y+1
        word(p+4).value=-6
        word(p+6).value=0
        ctypes.memset(ram+addr['visited'],1,22)
        if t!=(-(25 if args.pal else 30) if k in (4,5) else 0): return
        # One setup at spawn. Subsequent motion, contact and attacks run in game.
        for name,size in [('enemies',96),('woodland',128),('waves',16),('last_wave',8)]:
            ctypes.memset(ram+addr[name],0,size)
        byte(addr['campaign_items']+2).value=level
        byte(addr['blade_ticks']).value=67
        a,e=addr['woodland'],addr['enemies']
        p=addr['stage_player']
        origin=x,y
        word(e).value,word(e+2).value=origin
        byte(a+8).value=i-12
        byte(a+9).value=k
        byte(e+8).value=(12,3,8,6)[k-3]
        byte(e+9).value=1

    origin=None
    def after(n,video):
        if n<start: return
        index,t=divmod(n-start,100)
        tick=t+((t+1)//5 if args.pal else 0)
        if tick>48: return
        level,k,i=cases[index]
        a,e=addr['woodland'],addr['enemies']
        x,y=origin
        dx=(word(e).value-x)*16+word(a).value
        dy=(word(e+2).value-y)*16+word(a+2).value
        pose=(63,54,54,58)[k-3]+byte(a+10).value
        hp,flash=byte(e+8).value,byte(e+11).value
        state=(dx,dy,pose,hp,flash)
        ref=expected[level,i,tick]
        w,h,pitch,fmt,raw=video
        assert fmt==2
        colors=np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel()))
        counts=np.zeros((224,2),int)
        slot=0
        for _ in range(64):
            base=0xf900+slot*8
            y=(word(base).value&511)-128
            size=word(base+2).value
            bottom=y+8*(1+((size>>8)&3))
            if bottom>0 and y<224: counts[max(0,y):bottom]+=(1,8*(1+((size>>10)&3)))
            slot=size&127
            if not slot: break
        assert not slot
        peaks.append(counts.max(axis=0))
        rows.append((level,i,tick,*state,*ref,n,colors))
        if t in (6,12,24,28,31,36): gx.write_png(args.output/f'l{level}-r{i}-{t}.png',video)
    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    for i in range(len(cases)):
        events += [f'{start+100*i+d}:a:1' for d in (0,20 if args.pal else 24)]
    sys.argv=['motion','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(start+100*len(cases)-40),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events: sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'motion.csv',rows,fmt='%d',delimiter=',')
    print(len(rows),'samples',max((r[-1],r[-2]) for r in rows))
    assert len(rows)==len(cases)*(41 if args.pal else 49)
    print('lines',np.max(peaks,axis=0))
    assert np.all(np.max(peaks,axis=0)<=[16,256])
    assert max(r[-1] for r in rows)<=61
    for r in rows: assert r[3:8]==r[8:13],r

if __name__=='__main__':
    main()
