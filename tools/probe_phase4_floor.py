"""Sample support heights in the PCE room initializer, restoring work RAM per drop."""
from probe_stg1a_stream import (ROOT,SYSCARD,parse,decompress,make_system,initialize_room,
    camera_position,write_u16,write_work,call_source,player_position,signed8)
from concurrent.futures import ProcessPoolExecutor
import json
from cd_data import read_mode1_user_sectors
from probe_stg1a_floor import PHYSICS_ROUTINES


track=(ROOT/'build/extracted/data/track_02.bin').read_bytes()


def init(s,r,col=0):
    b=bytearray(read_mode1_user_sectors(track,s,40))
    b[24+r*8]=col+8
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    emu=make_system(state,SYSCARD.read_bytes())
    emu.mem[0x10a000:0x110000]=b[:0x6000]
    emu.vram[8192:]=b[0x6000:]
    initialize_room(emu,r)
    return emu


def drop(emu,x,h=80):
    camera0_x,camera0_y=camera_position(emu)
    world_x=x+camera0_x//16
    world_y=h+camera0_y//16
    camera_px=camera0_x//16
    screen_x=x
    screen_y=h
    write_u16(emu, 0x2568, 0x2581, world_x * 16)
    write_u16(emu, 0x2536, 0x254F, world_y * 16)
    write_work(emu, 0x29E6, camera_px * 16)
    write_work(emu, 0x29E7, (camera_px * 16) >> 8)
    write_work(emu, 0x2386, screen_x)
    write_work(emu, 0x238A, 0)
    write_work(emu, 0x2388, screen_y & 0xFF)
    write_work(emu, 0x2389, (screen_y >> 8) + 1)
    write_work(emu, 0x24A0, 0)
    write_work(emu, 0x24B9, 0)
    write_work(emu, 0x2398, 0)
    write_work(emu, 0x238D, 24)
    write_work(emu, 0x29EC, 0xFF)

    stable = 0
    previous_y = None
    landed = False
    updates = 0
    for updates in range(1, 60 + 1):
        write_work(emu, 0x202D, 0)
        write_work(emu, 0x202E, 0x3E)
        emu.cpu.zp_write(0x23, 0)
        emu.cpu.zp_write(0x22, 0)
        emu.mem[0x1F0000 + (0x3039 - 0x2000)] = 0
        emu.mem[0x1F0000 + (0x303A - 0x2000)] = 0
        for entry in PHYSICS_ROUTINES:
            returned, _steps = call_source(emu, entry)
            if not returned:
                break
        y_raw = player_position(emu)[1]
        if y_raw-camera0_y>256*16: break
        velocity = signed8(emu.read(0x24A0))
        if y_raw == previous_y and velocity == 0:
            stable += 1
            if stable >= 3:
                landed = True
                break
        else:
            stable = 0
        previous_y = y_raw

    return y_raw//16-camera0_y//16, landed


def page(job):
    sector,room,col=job
    emu=init(sector,room,col)
    initial=emu.mem[0x1f0000:0x1f2000]
    mpr=emu.cpu.mpr[:]
    assert camera_position(emu)==(col*256,room*(4096 if sector==464 else 8192))
    floors=[]
    for x in range(4,256,8):
        emu.mem[0x1f0000:0x1f2000]=initial
        emu.cpu.mpr=mpr[:]
        height,ok=drop(emu,x,64)
        floors.append(height if ok and 64<height<=256 else 0)
    return floors


if __name__=='__main__':
    from pack_phase4 import rooms,CACHE
    with ProcessPoolExecutor(max_workers=6) as pool:
        for s,r,b,a in rooms():
            jobs=[(s,r,i*16) for i in range(a.shape[1]//32)]
            samples=sum(pool.map(page,jobs),[])
            (CACHE/f'{s}-{r}/floor.json').write_text(json.dumps(samples))
            print(s,r,len(samples),samples.count(0),flush=True)
