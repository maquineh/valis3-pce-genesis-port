"""Replay PCE STG2B range and damage cases on GX with stationary actor fixtures."""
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
        cases=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)]
    assert len(cases)==16
    # Class 5 survives a charged level 3 wave. Keep the first flyer inside
    # for longer than hit_flash and put a protected one in the same path.
    cases.append(next(r for r in cases if (r['kind'],r['level'],r['full'])==(5,3,1)))
    ram=None
    start=2454
    peak=(0,0)
    lines=(0,0)
    results=[]
    def byte(a):
        return ctypes.c_uint8.from_address(ram+(a^1))
    def word(a):
        return ctypes.c_uint16.from_address(ram+a)

    def before(core,n):
        nonlocal ram
        if n==2350: ram=core.retro_get_memory_data(2)
        if n<start: return
        index,t=divmod(n-start,50)
        r=cases[index]
        kind=r['kind']
        if t==0:
            byte(addr['campaign_items']+2).value=r['level']
            # Both sides of $2B, including a possible 2-tick PAL update.
            byte(addr['blade_ticks']).value=42 if r['full'] else 40
        for i in range(8):
            e=addr['enemies']+12*i
            a=addr['woodland']+16*i
            if i>=4 or (index==16 and i==3):
                byte(a+9).value=byte(e+9).value=0
                continue
            # Pin motion only. The game owns projectile state, HP and flash.
            ctypes.memset(ram+a,0,16)
            byte(a+9).value=kind
            byte(a+13).value=10
            if kind==6: byte(a+14).value=1
            p=addr['stage_player']
            word(e).value=word(p).value+r['reach']+(i==1)
            word(e+2).value=word(p+2).value-4+{3:-16,4:0,5:0,6:8}[kind]-(r['ry']+i-2 if i>=2 else 0)
            if index==16:
                word(e).value=word(p).value+(32,72,48)[i]
                word(e+2).value=word(p+2).value-4
                if i==2: byte(a+12).value=max(0,30-t)
            byte(e+10).value=1
            if t==0:
                # Match forest_step when reusing an actor slot.
                byte(addr['last_wave']+i).value=0
                byte(e+8).value=r['hp']
                byte(e+9).value=1
                byte(e+11).value=0

    def after(n,video):
        nonlocal peak,lines
        if n<start: return
        index,t=divmod(n-start,50)
        r=cases[index]
        w,h,pitch,fmt,raw=video
        assert fmt==2
        colors=np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel()))
        peak=max(peak,(colors,n))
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
        lines=tuple(np.maximum(lines,counts.max(axis=0)))
        hp=[byte(addr['enemies']+12*i+8).value for i in range(4)]
        ticks=t+1+((t+1)//5 if args.pal else 0)
        loss=r['loss'] if ticks>=r['ticks'] else 0
        if index==16:
            assert hp[:3]==[2,2 if ticks>=21 else 8,8],(n,ticks,hp)
            if t==16: gx.write_png(args.output/'pierce.png',video)
            return
        assert hp==[r['hp']-loss,r['hp'],r['hp']-loss,r['hp']],(index,n,ticks,r,hp)
        if t==0: assert byte(addr['waves']+6).value==r['damage']
        if t==10: gx.write_png(args.output/f"kind{r['kind']}-lv{r['level']}-full{r['full']}.png",video)
        if t==49: results.append((index,*hp))

    events=['600:start:4','2250:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    events+=[f'{start+50*i}:a:1' for i in range(len(cases))]
    sys.argv=['range','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames',str(start+50*len(cases)),'--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events: sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    print('cases',len(results),'colors/frame',peak,'line peaks',lines)
    assert len(results)==16 and peak[0]<=61 and lines[0]<=16 and lines[1]<=256
    np.savetxt(args.output/'hp.csv',results,fmt='%d',delimiter=',')

if __name__=='__main__':
    main()
