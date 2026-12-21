"""Rebuild STG2A-C name tables with the resident PCE room initializer."""
from probe_phase4_floor import (ROOT,track,read_mode1_user_sectors,parse,decompress,
    make_system,SYSCARD,initialize_room,camera_position)
import numpy as np
from concurrent.futures import ProcessPoolExecutor

CACHE=ROOT/"build/phase2"



def capture(job):
    sector,r,x,y=job
    b=bytearray(read_mode1_user_sectors(track,sector,40))
    b[24+r*8:26+r*8]=bytes((x*16+8,y*16+8))
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    emu=make_system(state,SYSCARD.read_bytes())
    emu.mem[0x10a000:0x110000]=b[:0x6000]
    emu.vram[8192:]=b[0x6000:]
    initialize_room(emu,r)
    assert camera_position(emu)==(x*4096,y*4096),(job,camera_position(emu))
    return emu


def page(job):
    _,_,x,y=job
    e=capture(job)
    a=np.frombuffer(e.vram,dtype='<u2',count=4096).reshape(64,64)
    return a[(y%2)*32:(y%2+1)*32,(x%2)*32:(x%2+1)*32].copy()


if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for sector in (344,384,424):
            b=read_mode1_user_sectors(track,sector,40)
            for r in range(b[17]):
                x,y,end,bottom=b[20+r*8:24+r*8]
                cols=range(x//16,end//16+1)
                jobs=[(sector,r,i,j) for j in range(y//16,bottom//16+1) for i in cols]
                blocks=list(pool.map(page,jobs))
                w=len(cols)
                bat=np.vstack([np.hstack(blocks[i:i+w]) for i in range(0,len(jobs),w)])
                np.save(CACHE/f'{sector}-{r}.npy',bat)
                print(sector,r,bat.shape,len(set(bat.flat)))
