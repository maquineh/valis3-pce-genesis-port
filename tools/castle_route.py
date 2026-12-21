"""Controller planner for the two STG3A corridors, including moving lifts."""
from heapq import heappush,heappop
from pathlib import Path
import struct


def plan(room):
    data=(Path(__file__).resolve().parents[1]/'game/res/gfx'/f'castle{room}.bin').read_bytes()
    width=int.from_bytes(data[:2],'big')
    off=136+384*32+56*(width//8+width//16+16)
    floor=data[off:off+width//8]
    table=off+width//8+384
    motion=[]
    for i in range(2 if room==0 else 4):
        x,y,vx,vy,limit=struct.unpack_from('>HHbbH',data,table+8*i)
        disp=0
        samples=[(x,y,0,0)]
        for t in range(4000):
            before=disp>>4
            disp+=vx+vy
            d=(disp>>4)-before
            dx,dy=(d,0) if vx else (0,d)
            x+=dx
            y+=dy
            samples.append((x,y,dx,dy))
            if abs(disp>>8)>=limit:
                vx,vy=-vx,-vy
        motion.append(samples)

    def run(state,hold,right):
        t,x,feet,ride=state
        vy=0
        for j in range(64):
            t+=1
            if ride:
                _,_,dx,dy=motion[ride-1][t]
                x+=dx
                feet+=dy
            old=x
            x=min(width-16,x+right*2)
            h=floor[(x+8)//8]
            if not j and h and feet>h+8:
                x=old
                h=floor[(x+8)//8]
            vy=-18 if j<hold else min(24,vy+2)
            step=int(vy/4)
            dest=feet+(step or 1)
            ride=0
            if step>=0:
                for i in range(len(motion),0,-1):
                    ax,ay,_,_=motion[i-1][t]
                    if abs(x+8-ax)>=30 or feet>ay+7 or dest<ay: continue
                    if h and feet<=h+8 and h<ay: continue
                    ride=i
                    h=ay
                    break
                if h and feet<=h+8 and (dest>=h or (not j and h<=feet+8)):
                    return (t,x,h,ride)
            if dest<48 or dest>232: return
            feet=dest

    first=(0,120,floor[16],0)
    todo=[(0,first)]
    prev={first:None}
    best=0
    while todo:
        _,state=heappop(todo)
        t,x,feet,ride=state
        best=max(best,x)
        if x>=width-16:
            path=[]
            while prev[state]:
                parent,hold,right=prev[state]
                path.append((parent[0],state[0],hold,right))
                state=parent
            return width,path[::-1],t
        if t>3500 or x<best-240: continue
        for hold,right in [(0,1),(18,1),(24,1),(12,1),(6,1),(3,1),(15,1),(9,1),(1,1),(0,0)]:
            dest=run(state,hold,right)
            if not dest or dest in prev: continue
            u,z,h,r=dest
            prev[dest]=(state,hold,right)
            heappush(todo,(u-3*z,dest))
    raise ValueError((room,best))


if __name__=='__main__':
    for r in range(2):
        w,p,t=plan(r)
        print(w,len(p),t,sum(bool(q[2]) for q in p))
