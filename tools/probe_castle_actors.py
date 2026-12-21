"""Measure STG3A actors with an isolated PCE dispatcher and the local checkpoint."""
from probe_phase4_floor import (ROOT, SYSCARD, parse, decompress, make_system,
                                write_u16, write_work, signed8)
from probe_stg1a_event_objects import call, snapshot


def lift_positions(count):
    from pack_phase4 import read_mode1_user_sectors
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    emu=make_system(state,SYSCARD.read_bytes())
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),464,40)
    emu.mem[0x10a000:0x10c000]=block[:0x2000]
    def axis(addr,i):
        return (emu.read(addr+i)+signed8(emu.read(addr+16+i)))*16+emu.read(addr+80+i)//16
    for _ in range(count):
        yield [(axis(0xa044,i),axis(0xa03c,i)-32-256*r) for i,r in enumerate((0,0,1,1,1,1,2,2))]
        call(emu,0x53f1)


def sample(kind, count):
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    emu=make_system(state,SYSCARD.read_bytes())
    for i in range(24):
        write_work(emu,0x23d9+i,0)
    write_work(emu,0x20d6,10)
    write_work(emu,0x20d7,13)
    write_u16(emu,0x2568,0x2581,136*16)
    write_u16(emu,0x2536,0x254f,13*256)
    write_work(emu,0x29e7,0)
    write_work(emu,0x29e9,0)
    emu.cpu.a=kind
    emu.cpu.x=0
    call(emu,0x5729)
    if kind==7:
        write_work(emu,0x24a1+16,160)
        write_work(emu,0x24ba+16,224)
    for t in range(count):
        write_work(emu,0x22d0,t)
        write_u16(emu,0x2870+16,0x2889+16,168*16)
        call(emu,0x584d)
        actor=snapshot(emu,16)
        offset=signed8(emu.read(0x25b4+16))*256+emu.read(0x259b+16)
        yield (actor['current_frame'],offset,actor['y_12_4_raw']-208*16)


if __name__=='__main__':
    flight=[delta>>4 for _,delta,_ in sample(4,128)]
    source=(ROOT/'game/src/castle.c').read_text()
    table=source.split('flight[128]={')[1].split('};')[0]
    assert flight==[int(x) for x in table.split(',') if x.strip()]
    print('flight',flight)
    print('leap',[(pose,y) for pose,y,_ in sample(1,55)])
    print('arrow',[(pose,y) for pose,_,y in sample(7,32)])
