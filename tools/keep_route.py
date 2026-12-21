"""Plan pad-only ascent of STG2C using the packed collision grid."""
from collections import deque
from pathlib import Path
from functools import lru_cache

GRID=(Path(__file__).resolve().parents[1]/'game/res/gfx/keep0.bin').read_bytes()[-20480:]


@lru_cache(None)
def floor(x,y):
    v=GRID[(y>>3)*64+(x>>3)]
    return (y&~7)+v-1 if v else 0


def step(x,y,dx,hold):
    for i in range(75):
        x=min(464,max(32,x+dx))
        velocity=min(24,-18+2*max(0,i-hold+1)) if hold else min(24,2+2*i)
        dy=int(velocity/4)
        if dy>=0:
            low=y-5 if not i else y
            high=y+(5 if not i else dy)
            for offset in (low,low+8,low+16):
                h=floor(x+8,offset)
                if low<=h<=high:
                    return (x,h),i+1
        y+=dy
        if y>=2540 or y<48:break
    return None,0


def segment(start,goal):
    todo=deque([start])
    prev={start:None}
    while todo:
        here=todo.popleft()
        if goal(*here):
            path=[]
            while prev[here]:
                src,dx,hold,n=prev[here]
                path.append((src,dx,hold,n))
                here=src
            return path[::-1]
        for dx in (-2,2,0):
            for hold in (0,19,14,10,16):
                dest,n=step(*here,dx,hold)
                if dest and dest not in prev:
                    todo.append(dest)
                    prev[dest]=(here,dx,hold,n)
    raise ValueError(sorted(prev,key=lambda p:p[1])[:8])


def route():
    path=[]
    start=(248,2496)
    for tx,ty in ((32,1312),(416,800)):
        path.extend(segment(start,lambda x,y: abs(x-tx)<=4 and y==ty))
        pos,dx,hold,_=path[-1]
        start,_=step(*pos,dx,hold)
        dest,ticks=step(*start,0,19)
        assert dest==start
        path.append((start,0,19,ticks))
    return path+segment(start,lambda x,y: y<=144 and x<88)


if __name__=='__main__':
    path=route()
    print(len(path),sum(e[3] for e in path),[e[0] for e in path if e[2]])
