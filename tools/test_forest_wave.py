"""Exercise the STG2B timer, Yuko attack and recharge with a synthetic target and a real CONTINUE."""
import argparse
import ctypes
from pathlib import Path
import sys

import test_megacd_libretro as gx


def main():
    parser=argparse.ArgumentParser()
    for name in ('core','system','cue','artifacts','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--pal',action='store_true')
    parser.add_argument('--level',type=int,choices=(1,2,3),default=1)
    args=parser.parse_args()
    symbols=(args.artifacts/'build/stage2b.mmd.elf.sym').read_text()
    addr={v[2]:int(v[0],16)&65535 for line in symbols.splitlines()
          if len(v:=line.split())==3 and v[1] in ('b','B','A')}
    ram=None
    rows=[]
    def before(core,n):
        nonlocal ram
        if n==2350:
            ram=core.retro_get_memory_data(2)

        if n==2454:
            ctypes.c_uint8.from_address(ram+((addr['campaign_items']+2)^1)).value=args.level
        if n in (2454,2478):
            # A stationary class 3 target. Give it 10 HP to expose both losses.
            actor=addr['woodland']+7*16
            ctypes.memset(ram+actor,0,16)
            ctypes.c_uint8.from_address(ram+((actor+9)^1)).value=3
            a=addr['enemies']+7*12
            p=addr['stage_player']
            for k,d in ((0,24),(2,-20)):
                ctypes.c_uint16.from_address(ram+a+k).value=ctypes.c_uint16.from_address(ram+p+k).value+d
            for k,v in ((8,10),(9,1),(11,0)):
                ctypes.c_uint8.from_address(ram+((a+k)^1)).value=v

    def after(n,video):
        if n<2400: return
        byte=lambda a:ctypes.c_uint8.from_address(ram+(a^1)).value
        word=lambda a:ctypes.c_uint16.from_address(ram+a).value
        if byte(0xf500)!=4: return
        # Slot 9 lasts 23/31/39 steps. At +24 frames the second
        # shot takes slot 8 only if the first is still active.
        second_slot=n>=2478 and args.level>=2
        w=addr['waves']+8*second_slot
        rows.append((n,word(addr['forest_time'])*60-byte(addr['second_ticks']),word(w),byte(w+5),byte(w+6),byte(addr['enemies']+7*12+8),word(addr['stage_player']),word(addr['campaign_clock']),word(addr['shown_time'])))
        if n in (2454,2456,2478,2480,2519,2520,2970):print(rows[-1])
        if n in (2519,2970):gx.write_png(args.output/f'frame-{n}.png',video)

    events=['600:start:4','2250:start:4','2454:a:1','2478:a:1','2520:start:4','2860:down:4','2880:start:4']+[f'{2060+15*i}:right:4' for i in range(3)]
    sys.argv=['hud','--core',str(args.core),'--system',str(args.system),
              '--cue',str(args.cue),'--output',str(args.output),'--script-only',
              '--frames','3100','--no-audio-file','--expect-video','pal' if args.pal else 'ntsc']
    for event in events:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)

    r={a[0]:a for a in rows}
    assert any(a[7]==32768+r[2520][1] for a in rows if a[0]>2900)
    partial,full=((2,3),(3,4),(4,6))[args.level-1]
    assert r[2456][4:6]==(full,10-full)
    assert r[2480][4:6]==(partial,10-partial)
    saved=r[2520][1]
    resumed=next(a for a in rows if a[0]>2900 and a[7]==18000 and 23000<a[1]<=24000)
    print('ticks',saved,resumed)
    assert saved==resumed[1]
    assert any(a[8]==(saved+59)//60 for a in rows if a[0]>=resumed[0])
    assert r[2520][6]==resumed[6]

if __name__=='__main__':
    main()

