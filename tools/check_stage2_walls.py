"""Compare wall stops and vertical cutoffs against local STG2A routines."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from concurrent.futures import ProcessPoolExecutor
from probe_stage2_walls import capture, setup, step

# Room, centre, direction, inclusive foot limits from independent sweeps.
CASES = [(0,600,1,328,383),(0,568,-1,344,399),(0,2776,1,200,239),
         (1,56,1,184,239),(1,88,-1,184,223),(1,104,1,984,1039),
         (1,136,-1,993,1039),(1,88,1,1960,2015),(1,120,-1,1960,2015)]


def verify(case):
    room,x,d,lo,hi=case
    tests=[]
    for y in (lo-1,lo,hi,hi+1):
        e=capture((344,room,x//256,y//256+2*room))
        ram=e.mem[0x1f0000:0x1f2000]
        banks=e.cpu.mpr[:]
        for vy in (-10,0,10):
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            setup(e,room,x,y)
            nx,_,vx=step(e,room,d,1,vy)
            stop=lo<=y<=hi
            assert (vx==0)==stop,(case,y,vy,nx,vx)
            assert nx==(x if stop else x+d),(case,y,vy,nx,vx)
            for speed in (1,2,3):
                for approach in range(speed):
                    old=x-8-d*approach
                    new=old+speed*d
                    tests.append((old,new,y,x-8 if stop else new))
            tests.append((x-8-d*3,x-8,y,x-8))
    return tests


def main():
    src=Path('game/src').resolve()
    with ProcessPoolExecutor(4) as pool:
        records=list(pool.map(verify,CASES))
    with TemporaryDirectory() as folder:
        for room in (0,1):
            code=('#define COAST_WORLD\n' if not room else '')+r"""
#include <stdio.h>
typedef short s16;
typedef unsigned short u16;
#include "stage2_wall.h"
int main(void) {
  int a,b,y,want,n=0;
  while(scanf("%d%d%d%d",&a,&b,&y,&want)==4) {
    int got=stage2_wall(a,b,y);
    if (got!=want) {printf("%d->%d at %d got %d expected %d\n",a,b,y,got,want);return 1;}
    ++n;
  }
  printf("%d wall checks passed\n",n);
  return !n;
}
"""
            Path(folder,'wall.c').write_text(code)
            cmd=(['cl','/nologo','/std:c11','/I'+str(src),'wall.c'] if os.name=='nt'
                 else ['cc','-std=c11','-I'+str(src),'wall.c','-o','wall'])
            subprocess.run(cmd,cwd=folder,check=True)
            tests=''.join('%d %d %d %d\n'%t for case,rows in zip(CASES,records)
                          if case[0]==room for t in rows)
            subprocess.run([Path(folder,'wall.exe' if os.name=='nt' else 'wall')],
                           input=tests,text=True,check=True)


if __name__=='__main__':
    main()
