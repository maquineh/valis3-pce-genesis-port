"""Compare STG2A page boundaries and held inputs with the native C movement."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import os, subprocess
from probe_stage2_walls import capture, setup, step, write_u16, write_work


def cases(job):
    room,col,row=job
    e=capture((344,room,col,row+room*2))
    ram=e.mem[0x1f0000:0x1f2000]
    banks=e.cpu.mpr[:]
    samples=[]
    if room:
        points=[(x,row*256+y) for y in (0,1,7,8,248,254,255)
                for x in range(26,231,13)]
        points.extend((x,row*256+y) for x in range(29,230,19) for y in range(8,256,16))
    else:
        points=[(col*256+x,row*256+y) for x in (-15,-8,-7,-1,0,1,7,8,15)
                for y in range(0,256,8)] if col else []
        points.extend((col*256+x,row*256+y) for x in range(26,231,13)
                      for y in (0,1,248,254,255))
    for i,(x,y) in enumerate(points):
        for d in (-1,0,1):
            e.mem[0x1f0000:0x1f2000]=ram
            e.cpu.mpr[:]=banks
            setup(e,room,x,y)
            # Keep internal seams away from the off-screen gate at $4E47.
            top=max(0,min((2304 if room else 256),y-160))
            write_u16(e,0x29e8,0x29e9,(top+512*room)*16)
            write_work(e,0x2388,y-top)
            if not room:
                camera=max(0,min(2816,x-128))
                write_u16(e,0x29e6,0x29e7,camera*16)
                write_work(e,0x2386,x-camera)
            v=(0,12,20,-12,-20)[i%5]
            f=i%16
            write_work(e,0x24b9,v&255)
            write_work(e,0x238a,f*16)
            nx,_,speed=step(e,room,d)
            samples.append((x-8,y,d,v,f,int(nx)-8,speed,e.read(0x238a)))
    return samples


def check(room,rows):
    code=('#define COAST_WORLD\n' if not room else '')+r"""
#include <stdio.h>
typedef short s16;
typedef unsigned short u16;
#include "stage2_wall.h"
#include "stage2_motion.h"
int main(void){
 int x,y,d,v,f,nx,nv,nf,n=0,bad=0;
 while(scanf("%d%d%d%d%d%d%d%d",&x,&y,&d,&v,&f,&nx,&nv,&nf)==8){
   walk_speed=v; walk_fraction=f;
   u16 blocked;
   int start=motion_contact(x,y,&blocked);
   int got=start+motion_step(d,blocked);
   ++n;
   if(got!=nx || walk_speed!=nv || walk_fraction*16!=nf){
     if(++bad<=12) printf("x%d y%d d%d v%d f%d got %d %d %d expected %d %d %d\n",
       x,y,d,v,f,got,walk_speed,walk_fraction*16,nx,nv,nf);
   }
 }
 printf("%d mismatches in %d steps\n",bad,n);
 return bad!=0;
}
"""
    with TemporaryDirectory() as folder:
        Path(folder,'contacts.c').write_text(code)
        src=Path('game/src').resolve()
        cmd=(['cl','/nologo','/std:c11','/I'+str(src),'contacts.c'] if os.name=='nt'
             else ['cc','-I'+str(src),'contacts.c','-o','contacts'])
        subprocess.run(cmd,cwd=folder,check=True)
        subprocess.run([Path(folder,'contacts.exe' if os.name=='nt' else 'contacts')],
                       input=rows,text=True,check=True)


if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        for room in (0,1):
            jobs=[(room,c,r) for c in range(1 if room else 12) for r in range(10 if room else 2)]
            data=''.join(' '.join(map(str,t))+'\n' for page in pool.map(cases,jobs) for t in page)
            Path(f'build/contacts241-{room}.txt').write_text(data)
    for room in (0,1):
        check(room,Path(f'build/contacts241-{room}.txt').read_text())
