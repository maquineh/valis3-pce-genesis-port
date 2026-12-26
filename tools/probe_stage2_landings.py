"""Sample real STG2A player landings around slopes and platform edges."""
from concurrent.futures import ProcessPoolExecutor
from probe_stage2_shelves import scan


def sample(job):
    room,x,y=job
    _,runs=scan((room,x-4,x+12,y,1))
    return job,[h for left,right,h in runs for _ in range(left,right+1)]


if __name__=='__main__':
    jobs=[(1,96,920),(1,128,920),(1,96,1840),(1,128,1840),(1,160,1840),
          (1,64,1680),(1,96,1680),(1,32,1680),(0,1728,105),(0,2264,180)]
    jobs.extend([(1,90,1420),(1,160,1420),(0,562,300),(0,594,300),
                 (0,1490,130),(0,1536,110),(1,160,920),(1,224,1840),
                 (1,160,2060),(0,1776,170),(0,2264,120),(0,2096,370),
                 (1,74,520),(1,112,520),(0,1749,170),(1,113,1920),
                 (1,95,2310),(1,107,1792),(1,167,2050)])
    with ProcessPoolExecutor(3) as pool:
        for job,values in pool.map(sample,jobs):
            print(job,values,flush=True)
