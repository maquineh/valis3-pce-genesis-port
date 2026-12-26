"""TJCD0009 moving forest actors. Never overwrite an actor after $56D2."""
import argparse
import csv
from pathlib import Path
from probe_forest_wave import (Core, decompress, parse, read_mode1_user_sectors,
    track, capture, write_work, write_u16, call, call_until, PSG_SKIPS, read_u16)


def flights(core,bios,cue,state):
    c=Core(core,bios,cue)
    try:
        c.load_state(decompress(state))
        for n in range(147):
            c.mask=8 if n in (3,4) else 0
            c.lib.retro_run()
        seed=c.state()
        fields=parse(seed)
        assert fields['MPR'][2]==bytes.fromhex('ff f8 80 81 82 85 83 00')
        assert fields['CDRAM'][2][0xa000:0xa005]==b'STG2B'
        off=fields['BaseRAM'][0]
        for level in (2,3):
            b=bytearray(seed)
            b[off+0x38c]=level-1
            b[off+0x390]=b[off+0x391]=43+12*(level-1)
            c.load_state(bytes(b))
            path=[]
            for n in range(48):
                c.mask=int(n in (0,24))
                c.lib.retro_run()
                r=c.state()[off:off+8192]
                path.append({j:([r[a+j] for a in (0xa16,0xa49,0xaaf,0xe78,0xeab)],
                                r[0xdac+j]+256*r[0xddf+j]-512,
                                r[0xe12+j]+256*r[0xe45+j]-3328)
                             for j in (9,8) if r[0xa16+j]})
            assert len(path[24])==2
            yield level,path
    finally:
        c.close()



def run(record,path,dist,wait):
    b=read_mode1_user_sectors(track,384,40)
    page=b[0x980+record]//16
    e=capture((384,0,page,0))
    for i in range(24):write_work(e,0x23d9+i,0)
    e.cpu.x=9;e.cpu.y=record;call(e,0x56d2)
    def xy(a):return read_u16(e,a+9,a+34)
    x,y=xy(0x2870),xy(0x283e)
    px=x-16*dist
    write_u16(e,0x2568,0x2581,px)
    write_u16(e,0x2536,0x254f,y)
    for i in range(51):write_work(e,0x2a16+i,0)
    for n in range(-wait,65):
        write_work(e,0x22d0,n+wait)
        call(e,0x584d)
        for j in (9,8):write_work(e,0x2a16+j,0)
        if 0<=n<len(path):
            for j,(shot,dx,dy) in path[n].items():
                for a,v in zip((0x2a16,0x2a49,0x2aaf,0x2e78,0x2eab),shot):write_work(e,a+j,v)
                write_u16(e,0x2dac+j,0x2ddf+j,px+dx)
                write_u16(e,0x2e12+j,0x2e45+j,y+dy)
        call_until(e,0xc41c,set(),skips=PSG_SKIPS)
        r=lambda a:e.read(a+9)
        if n>=-1:yield n,xy(0x2870)-x,xy(0x283e)-y,r(0x246f),r(0x26f9),r(0x24ec),r(0x2906),r(0x23d9),r(0x24ba),r(0x24a1)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('core','bios','cue','state','csv'): parser.add_argument(name,type=Path)
    args=parser.parse_args()
    block=read_mode1_user_sectors(track,384,40)
    with args.csv.open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow('level record kind tick dx16 dy16 pose hp flash latch flags vx vy'.split())
        for level,path in flights(args.core,args.bios,args.cue,args.state):
            for record in range(12,34):
                kind=block[0x9dc+record]&15
                for row in run(record,path,44 if kind==3 else 60,30 if kind in (4,5) else 0):
                    out.writerow((level,record,kind,*row))
