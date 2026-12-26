"""Scan overlapping STG2A floors using independent drops in each camera page."""
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from probe_phase2 import capture
from probe_phase4_floor import drop


def scan(job):
    room,start,end,y,step=job
    heights=[]
    page=y//256
    for col,xs in groupby(range(start,end,step),lambda x:x//256):
        e=capture((344,room,col,page+2*room))
        ram=e.mem[0x1f0000:0x1f2000]
        banks=e.cpu.mpr[:]
        for x in xs:
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            h,ok=drop(e,x%256,y%256)
            heights.append((x,page*256+h if ok else None))
    return job,[(a[0][0],a[-1][0],h) for h,g in groupby(heights,lambda p:p[1]) for a in [list(g)]]


# (room, first x, exclusive end, drop y, stride). The last field
# outside each job limits comparison to the visible page.
CASES = [
    ((0,2768,2832,120,1),255),
    ((0,2768,2832,180,1),255),
    ((0,2900,2940,120,1),255),
    ((0,1490,1541,110,1),255),
    ((1,152,235,930,1),1023),
    ((0,1270,1390,180,1),255),
    ((0,1298,1314,110,1),255),
    ((0,1240,1328,256,1),320),
    ((0,1744,1764,256,1),360),
    ((0,1878,1906,256,1),300),
    ((0,1876,1920,276,1),300),
    *[((0,1916,1976,y,1),360) for y in (300,320,332,340)],
    ((0,1978,2004,256,1),370),
    ((0,2096,2304,166,1),255),
    ((0,2132,2146,110,1),255),
    ((0,2256,2268,110,1),255),
    ((0,2304,2320,180,1),255),
    ((0,2320,2456,256,1),320),
    ((0,2448,2464,110,1),255),
    ((0,2116,2134,300,1),440),
    ((0,2268,2286,300,1),440),
    ((0,2324,2404,344,1),440),
]


if __name__=='__main__':
    jobs=[job for job,_ in CASES]

    with ProcessPoolExecutor(5) as pool:
        for result in pool.map(scan,jobs):
            print(result,flush=True)
