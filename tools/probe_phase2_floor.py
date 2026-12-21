"""Measure walkable STG2 terrain with the resident game's physics."""
import json
from concurrent.futures import ProcessPoolExecutor
from probe_phase2 import CACHE,capture
from probe_phase4_floor import drop


def page(job):
    e=capture(job)
    ram=e.mem[0x1f0000:0x1f2000]
    mpr=e.cpu.mpr[:]
    heights=[]
    for x in range(4,256,8):
        e.mem[0x1f0000:0x1f2000]=ram
        e.cpu.mpr=mpr[:]
        h,ok=drop(e,x,48)
        heights.append(h if ok and 48<h<=256 else 0)
    return heights


if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for sector,room,y,count in [(384,0,0,12),(384,1,2,10),(344,0,1,12),(344,0,0,12)]:
            jobs=[(sector,room,x,y) for x in range(count)]
            heights=sum(pool.map(page,jobs),[])
            (CACHE/f'{sector}-{room}-{y}.json').write_text(json.dumps(heights))
            print(sector,room,y,len(heights),heights.count(0),flush=True)
