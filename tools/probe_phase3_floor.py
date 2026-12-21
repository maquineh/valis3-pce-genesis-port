"""Probe the two long corridors of the ice castle."""
from concurrent.futures import ProcessPoolExecutor
import json
from pack_phase4 import CACHE, sample, read_mode1_user_sectors
from probe_phase4_floor import page, track

if __name__=="__main__":
    block=read_mode1_user_sectors(track,464,40)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for room in range(2):
            bat=sample(464,room,block)
            jobs=[(464,room,i*16) for i in range(bat.shape[1]//32)]
            samples=sum(pool.map(page,jobs),[])
            (CACHE/f'464-{room}/floor.json').write_text(json.dumps(samples))
            print(room,len(samples),samples.count(0),flush=True)
