"""Rebuild both STG3B name tables with the resident PCE room initializer."""
from probe_phase4_floor import (ROOT,track,read_mode1_user_sectors,parse,decompress,
    make_system,SYSCARD,initialize_room,camera_position)
import numpy as np
from concurrent.futures import ProcessPoolExecutor
CACHE=ROOT/"build/phase3b"


def sample_at(x,y):
    r=int(x==15)
    b=bytearray(read_mode1_user_sectors(track,504,40))
    b[24+r*8:26+r*8]=bytes((x*16+8,y))
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    emu=make_system(state,SYSCARD.read_bytes())
    emu.mem[0x10a000:0x110000]=b[:0x6000]
    emu.vram[8192:]=b[0x6000:]
    initialize_room(emu,r)
    return emu

def page(job):
    x,y=job
    e=sample_at(x,y*16+8)
    assert camera_position(e)==(x*4096,y*4096)
    a=np.frombuffer(e.vram,dtype='<u2',count=4096).reshape(64,64)
    return a[(y%2)*32:(y%2+1)*32,(x%2)*32:(x%2+1)*32].copy()


if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for room,(start,w,h) in enumerate(((0,15,8),(15,1,2))):
            jobs=[(x,y) for y in range(h) for x in range(start,start+w)]
            blocks=list(pool.map(page,jobs))
            bat=np.vstack([np.hstack(blocks[i:i+w]) for i in range(0,len(jobs),w)])
            np.save(CACHE/f'room{room}.npy',bat)
            print(room,bat.shape,len(set(bat.flat)))
