"""Check raw STG2A horizontal speed, fraction and neutral recovery and held directions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,os
from probe_stage2_walls import capture,setup,step,write_u16,write_work


def verify(room,folder):
    code=('#define COAST_WORLD\n' if not room else '')+r"""
#include <stdio.h>
typedef short s16;
typedef unsigned short u16;
#include "stage2_wall.h"
#include "stage2_motion.h"
int main(void){
 int x,y,d,speed,frac,target,n=0;
 while(scanf("%d%d%d%d%d%d",&x,&y,&d,&speed,&frac,&target)==6){
   if(d==2){motion_reset();d=0;}
   if(d==3 || d==-3){motion_reset();d/=3;}
   u16 blocked;
   x=motion_contact(x,y,&blocked);
   int got=x+motion_step(d,blocked);
   ++n;
   if(got!=target || walk_speed!=speed || walk_fraction*16!=frac){
     printf("%d x %d got %d %d %d expected %d %d %d\n",n,x,got,walk_speed,walk_fraction*16,target,speed,frac);
     return 1;
   }
 }
 printf("%d motion steps verified\n",n);
}
"""
    Path(folder,'motion.c').write_text(code)
    src=Path('game/src').resolve()
    cmd=(['cl','/nologo','/std:c11','/I'+str(src),'motion.c'] if os.name=='nt'
         else ['cc','-I'+str(src),'motion.c','-o','motion'])
    subprocess.run(cmd,cwd=folder,check=True)
    rows=[]
    x,y=(104,2496) if room else (104,448)
    e=capture((344,room,0,y//256+2*room))
    setup(e,room,x,y)
    for d in [1]*12+[0]*20+[-1]*9+[1]*7+[-1]*11+[0]*23:
        nx,_,v=step(e,room,d)
        rows.append((x-8,y,d,v,e.read(0x238a),int(nx)-8))
        x=int(nx)
    for edge,y in ([(56,200),(104,1000),(56,230),(136,1000)] if room else [(600,340),(568,360)]):
        e=capture((344,room,edge//256,y//256+2*room))
        ram=e.mem[0x1f0000:0x1f2000]
        banks=e.cpu.mpr[:]
        for x in range(edge-8,edge+17):
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            setup(e,room,x,y)
            nx,_,v=step(e,room,0)
            rows.append((x-8,y,2,v,e.read(0x238a),int(nx)-8))
    # Carry velocity and fraction through held input. The source supplies
    # each new foot height, keeping this a horizontal movement comparison.
    starts=([(67,184),(105,1000),(130,1031),(65,2055)] if room else
            [(497,376),(512,352),(767,328),(1319,248)])
    for cx,cy in starts:
        e=capture((344,room,cx//256,cy//256+2*room))
        ram=e.mem[0x1f0000:0x1f2000]
        banks=e.cpu.mpr[:]
        for direction in (-1,1):
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            setup(e,room,cx,cy)
            top=min(2304 if room else 256,cy-160)
            write_u16(e,0x29e8,0x29e9,(top+512*room)*16)
            write_work(e,0x2388,cy-top)
            if not room:
                write_u16(e,0x29e6,0x29e7,(cx-128)*16)
                write_work(e,0x2386,128)
            x,y=cx,cy
            for tick in range(12):
                nx,ny,v=step(e,room,direction)
                rows.append((int(x)-8,int(y),direction if tick else direction*3,
                             v,e.read(0x238a),int(nx)-8))
                x,y=nx,ny
    subprocess.run([Path(folder,'motion.exe' if os.name=='nt' else 'motion')],
                   input=''.join('%d %d %d %d %d %d\n'%row for row in rows),text=True,check=True)


if __name__=='__main__':
    with TemporaryDirectory() as folder:
        for room in (0,1):
            verify(room,folder)
