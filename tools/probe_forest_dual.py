"""STG2B two-wave oracle. Live Beetle projectiles and controlled HuC6280 contacts."""
import argparse
import csv
from pathlib import Path
from probe_forest_wave import (Core, decompress, parse, actor, call, write_work,
                               read_u16, write_u16, call_until, PSG_SKIPS)


def capture_pair(core,bios,cue,state):
    machine=Core(core,bios,cue)
    try:
        machine.load_state(decompress(state))
        for n in range(147):
            machine.mask=8 if n in (3,4) else 0
            machine.lib.retro_run()
        seed=machine.state()
        fields=parse(seed)
        assert fields['MPR'][2]==bytes.fromhex('ff f8 80 81 82 85 83 00')
        assert fields['CDRAM'][2][0xa000:0xa005]==b'STG2B'
        off=fields['BaseRAM'][0]
        for speed in (0,1):
            for delay in (12,23,24,30):
                b=bytearray(seed)
                b[off+0x38c]=2
                b[off+0x390:off+0x393]=bytes((67,67,speed))
                machine.load_state(bytes(b))
                both=[]
                for n in range(48):
                    machine.mask=int(n in (0,delay))
                    machine.lib.retro_run()
                    r=machine.state()[off:off+8192]
                    slots=[i for i in range(17) if r[0xa16+i]]
                    if n==delay:
                        assert slots==([9] if delay<24 else [8,9])
                        if delay>=24:
                            assert r[0xa51]==(6 if speed and delay==30 else 4)
                        else:
                            assert r[0x390]==delay+speed*(delay//2)
                    if len(slots)==2:
                        both.append(n)
                        if n==24 and not speed:
                            pair={(a,j):r[a-8192+j] for j in slots
                                  for a in (0x2a16,0x2a49,0x2aaf,0x2e78,0x2eab)}
                    if delay==24:
                        for j in slots:
                            x=(r[0xdac+j]+256*r[0xddf+j])//16
                            assert x==50+2*(n-(24 if j==8 else 0))
                assert both==list(range(delay,39)) if delay>=24 else not both
        return pair
    finally:
        machine.close()


def scan(pair,case):
    e=actor(3,5,22)
    # A second stationary actor in slot 10 verifies independent piercing.
    e.cpu.x=10
    e.cpu.y=22
    call(e,0x56d2)
    call(e,0x584d)
    for i in (9,10):
        write_work(e,0x26f9+i,60)
        write_work(e,0x2712+i,0)
    for (a,j),v in pair.items(): write_work(e,a+j,v)
    x=read_u16(e,0x28d4+9,0x28ed+9)
    y=read_u16(e,0x28a2+9,0x28bb+9)
    for t in range(32):
        if t: call(e,0x584d)
        # Free flight starts on the second press. Other cases pin positions
        # and extend the overlap to isolate the last-slot latch.
        for j in (9,8):
            dx=0
            if case=='flight':
                dx=2+2*t-(48 if j==8 else 0)
                if t>=(15 if j==9 else 23): write_work(e,0x2a16+j,0)
            elif case=='gap':
                if j==8 or t in (5,11): dx=40
            elif case=='held' and j==8: dx=40
            write_u16(e,0x2dac+j,0x2ddf+j,x+16*dx)
            write_u16(e,0x2e12+j,0x2e45+j,y)
        call_until(e,0xc41c,set(),skips=PSG_SKIPS)
        def stats(i):
            return tuple(e.read(a+i) for a in (0x26f9,0x24ec,0x291f))
        hp,flash,last=stats(9)
        assert stats(10)==stats(9),(case,t,stats(9),stats(10))
        assert hp=={'flight':54-4*(t>=22), 'held':54,'gap':54-6*(t>=12),
                    'pair':54-4*(t>=10)-6*(t>=20)-4*(t>=30)}[case],(case,t,hp)
        yield case,t,hp,flash,last


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('core','bios','cue','state','csv'): parser.add_argument(name,type=Path)
    args=parser.parse_args()
    pair=capture_pair(args.core,args.bios,args.cue,args.state)
    with args.csv.open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(('case','tick','hp','flash','slot'))
        for case in ('flight','held','gap','pair'):
            out.writerows(scan(pair,case))
