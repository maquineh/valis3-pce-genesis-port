"""Compare flat STG2A trajectories with TJCD0009 track 02, sector 344."""
from pathlib import Path
import subprocess
import sys
from probe_stage2_walls import (capture, setup, write_work, call_source,
    player_position, signed8, PHYSICS_ROUTINES)


def traces():
    for room,x,floor in [(0,2880,160),(1,88,2496)]:
        e=capture((344,room,x//256,floor//256+room*2))
        ram=e.mem[0x1f0000:0x1f2000]
        banks=e.cpu.mpr[:]
        for hold in (-48,-32,1,2,3,4,8,19,40,41,42):
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            setup(e,room,x,floor+min(0,hold))
            for i in range(-1 if hold>0 else 0,60):
                hit=int(i==0 and hold>0)
                pad=int(0<=i<hold)
                if not i and hold>=41: pad|=16 if hold==41 else 48
                for k,v in [(0x202d,0),(0x202e,62),(0x3039,hit),(0x303a,pad)]:
                    write_work(e,k,v)
                e.cpu.zp_write(0x23,pad)
                e.cpu.zp_write(0x22,hit)
                for entry in PHYSICS_ROUTINES:
                    assert call_source(e,entry)[0]
                y=player_position(e)[1]//16-room*512
                v=signed8(e.read(0x24a0))
                if i<0:
                    assert (y,v)==(floor,0)
                    continue
                yield room,hold,i,y-floor,v
                if not v:
                    assert y==floor
                    break
            else:
                raise AssertionError('no landing')


C=r"""
#include <stdio.h>
typedef unsigned char u8;
typedef short s16;
typedef struct {s16 vy,grounded;} StagePhysics;
static s16 hurt_vertical(StagePhysics *p){return 0;}
#include "stage2_vertical.h"
int main(void){
  int room,h,i,y,v,n=0,m=0;
  StagePhysics p={0};
  u8 left=0;
  int feet=0;
  while(scanf("%d%d%d%d%d",&room,&h,&i,&y,&v)==5){
    int limit=jump_duration(h>=41,h==42);
    if(!i){p.vy=0;p.grounded=1;feet=h>0?0:h;left=h>0?limit:0;}
    int dy=stage2_vertical(&p,&left,i<h,0);
    if(p.vy>0 && feet>=0 && feet<=source_descent(p.vy)){
      feet=0;p.vy=0;p.grounded=1;
    }else{feet+=dy;p.grounded=0;}
    if(feet!=y || p.vy!=2*v){
      printf("room %d hold %d frame %d got %d %d expected %d %d\n",
             room,h,i,feet,p.vy,y,2*v);
      return 1;
    }
    if(h>0)n++;else m++;
  }
  printf("%d campaign jump steps, %d free fall steps\n",n,m);
  return !(n && m);
}
"""

if __name__=='__main__':
    folder=Path('build').resolve()
    rows=''.join(' '.join(map(str,t))+'\n' for t in traces())
    (folder/'vertical242.txt').write_text(rows)
    (folder/'vertical242.c').write_text(C)
    subprocess.run(['cl','/nologo','/std:c11','/I../game/src','vertical242.c'],
                   cwd=folder,check=True)
    subprocess.run([folder/'vertical242.exe'],input=rows,text=True,check=True)

    # Final Genesis Plus GX routes. Signed hold < 0 denotes free fall
    # starting that many pixels above a flat shelf.
    for arg in sys.argv[1:]:
        route=Path(arg)/'route.csv'
        frames=[list(map(int,l.split(','))) for l in route.read_text().splitlines()[1:]]
        count=0
        for hold,x in [(19,997),(-32,1918),(-32,2908)]:
            start=next(i for i,r in enumerate(frames[:-1])
                       if r[7]==3 and abs(r[2]-x)<=2 and r[4]==1 and not frames[i+1][4])
            baseline=frames[start][3]-min(hold,0)
            for line in rows.splitlines():
                room,h,t,dy,v=map(int,line.split())
                if room or h!=hold:
                    continue
                f=frames[start+1+t]
                assert (f[3],f[4])==(baseline+dy,int(v==0)),(arg,x,t,f,dy,v)
                count+=1
        print(route,count,'GX frames matched')
