"""Compare the game's beetle code against raw PC Engine actor records."""
import struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'build/stg1a-rooftops-20261212'

def ram(f,n):
    f.seek((n-1950)*9732+(n//8-1949//8)*65536+1540)
    return f.read(8192)

def coord(a,j):
    return a[j]+256*a[j+25]

def actor(a,i):
    return (coord(a,0x569+i)//16,coord(a,0x537+i)//8-1024,
            (a[0x4ba+i]-256 if a[0x4ba+i]>=128 else a[0x4ba+i])//16 & 255,a[0x99c+i],a[0x776+i]%4,a[0x78f+i])

def write(folder):
    folder.mkdir(exist_ok=True)
    (folder/'stage1a_beetle.h').write_bytes((ROOT/'game/src/stage1a_beetle.h').read_bytes())
    floor=(ROOT/'game/res/gfx/stage1a_roof_floor.bin').read_bytes()
    with (folder/'check.c').open('w') as out:
        print('#include <stdio.h>\n#include <stdint.h>\ntypedef int8_t s8; typedef uint8_t u8; typedef int16_t s16; typedef uint16_t u16;',file=out)
        print('#include "stage1a_beetle.h"',file=out)
        print('const u8 res_roof_floor[]={'+','.join(map(str,floor))+'};',file=out)
        print(r"""
int main(void) {
  int n,px,xx,yy,vx,vy,p,t,reset,total=0,errors=0;
  s16 x=0,y=0;
  BeetleMotion m={0};
  while(scanf("%d%d%d%d%d%d%d%d%d",&reset,&n,&px,&xx,&yy,&vx,&vy,&p,&t)==9) {
    if(reset==2) {
      ++total;
      if(beetle_return(xx,px)!=yy) { ++errors; printf("return mismatch %d at %d\n",xx,n); }
      continue;
    }
    if(reset) {
      x=xx; y=yy/2;
      m=(BeetleMotion){(s8)vx,(s8)vy,yy&1,p,t,0};
      continue;
    }
    beetle_step(px,&x,&y,&m);
    ++total;
    if(x!=xx || y*2+m.half!=yy || (u8)m.vx!=vx || (u8)m.vy!=vy || m.phase!=p || m.delay!=t) {
      if(errors++<12) printf("frame %d expected %d %d %d %d %d %d got %d %d %d %d %d %d\n",n,xx,yy,vx,vy,p,t,x,y*2+m.half,(u8)m.vx,(u8)m.vy,m.phase,m.delay);
    }
  }
  printf("%d updates, %d mismatches\n",total,errors);
  return errors || !total;
}
""",file=out)
    with (folder/'frames.txt').open('w') as out:
        # Check every camera position between falling out and reactivation.
        with (D/'boss1/live.bin').open('rb') as f:
            for spawn,start,end,slot in [(392,2541,2586,None),(440,2586,2586,9),(1192,3009,3189,7)]:
                for n in range(start,end+1):
                    a=ram(f,n)
                    camera=struct.unpack_from('<H',a,0x9e6)[0]//16
                    expected=int(slot is not None and n==end)
                    if expected:
                        assert actor(a,slot)[0]==spawn
                    print(2,n,camera,spawn,expected,0,0,0,0,file=out)
        for name,i,start,end in [('boss1',9,2175,2539),('boss1',8,2216,2584),
                                 ('boss1',9,2872,3007),('boss1',9,3020,3490),
                                 ('boss1',7,3189,3690),('star7',9,2196,2479)]:
            with (D/name/'live.bin').open('rb') as f:
                for n in range(start,end+1):
                    a=ram(f,n)
                    print(int(n==start),n,coord(a,0x568)//16,*actor(a,i),file=out)

if __name__=='__main__':
    write(D/'beetle_check')
