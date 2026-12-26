"""Exercise the STG2B timer, Yuko attack and recharge without RAM writes."""
import argparse
import ctypes
from pathlib import Path
import sys

import numpy as np
import test_megacd_libretro as gx


def main():
    parser=argparse.ArgumentParser()
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage2b.mmd.elf.sym').read_text()
    addr={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
          if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    ram=None
    rows=[]
    shots=[]
    peaks=[]
    def before(core,n):
        nonlocal ram
        if n==2350:
            ram=core.retro_get_memory_data(2)

    def after(n,video):
        if n<2350:
            return
        byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
        word=lambda a:ctypes.c_uint16.from_address(ram+a).value
        if byte(0xf500)!=4:
            return
        w,h,pitch,fmt,raw=video
        assert fmt==2
        pixels=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
        count=np.count_nonzero(np.bincount(pixels.ravel()))
        if count<20:
            return
        timer=word(addr['shown_time'])
        charge=byte(addr['shown_blade'])
        swing=byte(addr['swing'])
        tile=word(0xf904)&2047
        fill=np.count_nonzero(pixels[32,40:128])
        if 2450<=n<=2500:
            slot=0
            lines=np.zeros((224,2),int)
            parts=[]
            for _ in range(64):
                base=0xf900+8*slot
                y,size,attr,x=(word(base+k) for k in (0,2,4,6))
                y=(y&511)-128
                height=8*(1+((size>>8)&3))
                width=8*(1+((size>>10)&3))
                if y+height>0 and y<224:
                    lines[max(y,0):y+height]+=(1,width)
                if 976<=attr&2047<988:
                    parts.append((attr,x&511,y))
                slot=size&127
                if not slot: break
            assert not slot
            peaks.append(lines.max(axis=0))
            if parts:
                assert len(parts)==2
                assert [a for a,x,y in parts]==[0x6000+976,0x6000+984]
                assert parts[1][2]-parts[0][2]==32
                shots.append((n,parts[0][1]-128))
        if n==2450:
            # MD CRAM $E60 blue highlights in Yuko's standing pose, absent from Cham.
            hair=pixels[143:164,28:55]
            assert np.count_nonzero(hair==0x033d)>=8
        rows.append((n,timer,charge,swing,tile,fill,count))
        if n in (2450,2456,2460,2464,2469,2475,2500,2560):
            gx.write_png(args.output/f'frame-{n}.png',video)

    events=['600:start:4','2250:start:4','2454:a:1']+[f'{2060+15*i}:right:4' for i in range(3)]
    sys.argv=['hud','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','2670','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    np.savetxt(args.output/'hud.csv',rows,fmt='%d',delimiter=',',
               header='frame,time,blade,swing,tile,fill,colors')
    assert max(r[-1] for r in rows)<=61
    print('Wave',shots,'line peaks',np.max(peaks,axis=0))
    assert np.all(np.max(peaks,axis=0)<=[16,256])
    assert shots==[(2454+i,50+2*(i+((i+1)//5 if args.pal else 0)))
                   for i in range(19 if args.pal else 23)]
    assert rows[0][1]==400
    assert all(b[1] in (a[1],a[1]-1) for a,b in zip(rows,rows[1:]))
    changes=[b[0] for a,b in zip(rows,rows[1:]) if b[1]!=a[1]]
    print('TIME',changes)
    assert len(changes)>=3 and all(b-a==(50 if args.pal else 60) for a,b in zip(changes,changes[1:]))
    start=next(r[0] for r in rows if r[2]==0)
    end=next(r[0] for r in rows if r[0]>start and r[2]==43)
    print('Blade',start,end,'poses',sorted({r[4] for r in rows if r[3]}))
    assert end-start in ((35,36) if args.pal else (43,))
    poses=[r[4] for r in rows if r[3]]
    # PAL can enter the swing at any phase of the 6:5 accumulator.
    native=[1000]*4+[400]*4+[1048]*3+[1096]*12
    if args.pal:
        assert any(poses==[native[t] for i in range(23)
                           if (t:=i+(i+phase)//5)<23] for phase in range(5))
    else:
        assert poses==native
    # The scanout can present the current or previous VBlank.
    fills={r[0]:r[5] for r in rows}
    assert 1 in (fills[start],fills[start+1]) and fills[end+1]==88
    assert len(set(fills.values()))>=30


if __name__=='__main__':
    main()
