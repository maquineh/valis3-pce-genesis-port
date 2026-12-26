"""TJCD0009 STG2B. Fire II on Beetle, replay its shot in the resident collision scan."""
import argparse
import csv
from pathlib import Path
from pce_input_oracle import Core, decompress
from pce_state import parse
from probe_castle_actors import call, write_work, write_u16, snapshot
from probe_phase2 import capture, track, read_mode1_user_sectors
from probe_stg1a_wave_targets import actor_status, call_until, PSG_SKIPS, read_u16


def shots(core, bios, cue, state):
    c=Core(core,bios,cue)
    try:
        c.load_state(decompress(state))
        for n in range(147):
            c.mask=8 if n in (3,4) else 0
            c.lib.retro_run()
        seed=c.state()
        fields=parse(seed)
        off=fields['BaseRAM'][0]
        assert fields['MPR'][2]==bytes.fromhex('ff f8 80 81 82 85 83 00')
        assert fields['CDRAM'][2][0xa000:0xa005]==b'STG2B'
        for level in (2,3):
            for charge in (24,41,42,43+12*(level-1)):
                # $CA77 advances the counter before $489C compares it with $2B.
                b=bytearray(seed)
                b[off+0x38c]=level-1
                b[off+0x391]=43+12*(level-1)
                b[off+0x390]=charge
                c.load_state(bytes(b))
                path=[]
                for n in range(45):
                    c.mask=int(n==0)
                    c.lib.retro_run()
                    r=c.state()[off:off+8192]
                    if not n:
                        shot={a:r[a-8192+9] for a in (0x2a16,0x2aaf,0x2a49,0x2e78,0x2eab)}
                    if not r[0xa1f]: break
                    path.append((r[0xdb5]+256*r[0xde8])//16-32)
                full=charge>=42
                assert path==list(range(18,16+16*level+32*full,2)),path
                assert shot[0x2a49]==((3,4),(4,6))[level-2][full]
                if charge not in (41,42):
                    yield level,full,shot,path
    finally:
        c.close()


def actor(kind,page,record):
    e=capture((384,0,page,0))
    for i in range(24): write_work(e,0x23d9+i,0)
    e.cpu.x=9
    e.cpu.y=record
    call(e,0x56d2)
    x=snapshot(e,9)['x_12_4_raw']
    write_u16(e,0x2568,0x2581,x-960)
    write_u16(e,0x2536,0x254f,176*16)
    for t in range(30):
        call(e,0x584d)
        assert e.read(0x251e+9)==(29-t if kind in (4,5) else 0)
    for i in range(51): write_work(e,0x2a16+i,0)
    return e


def measure(e,shot):
    for a,v in shot.items(): write_work(e,a+9,v)
    ram=bytes(e.mem[0x1f0000:0x1f2000])
    hp=actor_status(e,9)['hp']
    def hit(dx,dy):
        e.mem[0x1f0000:0x1f2000]=ram
        for a,b,d in ((0x28d4,0x2dac,dx),(0x28a2,0x2e12,dy)):
            write_u16(e,b+9,b+60,read_u16(e,a+9,a+34)+16*d)
        call_until(e,0xc41c,set(),skips=PSG_SKIPS)
        status=actor_status(e,9)
        assert e.read(0x2a1f)==255
        assert status['hp']==max(0,hp-shot[0x2a49]*status['wave_contacts'])
        return status['wave_contacts']
    assert hit(0,0)
    loss=hp-actor_status(e,9)['hp']
    radii=[]
    for axis in (0,1):
        def check(d): return hit(0,d) if axis else hit(d,0)
        radius=next(i-1 for i in range(1,65) if not check(i))
        assert check(-radius) and not check(-radius-1)
        radii.append(radius)
    e.mem[0x1f0000:0x1f2000]=ram
    return hp,loss,*radii


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('core','bios','cue','state','csv'): parser.add_argument(name,type=Path)
    args=parser.parse_args()
    cases=list(shots(args.core,args.bios,args.cue,args.state))
    detail=args.csv.with_name(args.csv.stem+'-records.csv')
    with args.csv.open('w',newline='') as f, detail.open('w',newline='') as g:
        records=csv.writer(g)
        records.writerow('record kind level full ticks center damage hp loss rx ry reach'.split())
        out=csv.writer(f)
        out.writerow('kind level full ticks center damage hp loss rx ry reach'.split())
        block=read_mode1_user_sectors(track,384,40)
        groups={}
        for record in range(12,34):
            kind=block[0x9dc+record]&15
            page=block[0x980+record]//16
            e=actor(kind,page,record)
            for level,full,shot,path in cases:
                hp,loss,rx,ry=measure(e,shot)
                key=kind,level,int(full)
                values=len(path),path[-1],shot[0x2a49],hp,loss,rx,ry,path[-1]+rx
                records.writerow((record,*key,*values))
                assert groups.setdefault(key,values)==values,(record,key,values)
        assert len(groups)==16
        for key in sorted(groups): out.writerow(key+groups[key])
