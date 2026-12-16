"""Compare the game's beetle code against raw PC Engine actor records."""
import argparse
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

# Source movie is boss1/input.mcm. Each pair is input duration and pad bits.
# Replay in Mednafen with STG1A_ROOFTOPS=1, STG1A_OBSERVATION=/capture/live.bin.
REVERSE = {
    'back30a': (2587, [(37,128),(19,129),(348,128)], 2970),
    'back30c': (2664, [(36,128),(20,129),(32,128),(20,129),(35,128),(20,129),(335,128)], 3150),
    'back30e': (3021, [(35,128),(20,129),(40,128),(20,129),(40,128),(20,129),(125,128)], 3335),
    'back30j': (2184, [(19,33),(13,32),(150,128),(164,32),(19,33),(90,32)], 2630),
}


def reverse_movies(target):
    source=(D/'boss1/input.mcm').read_bytes()
    start=struct.unpack_from('<I',source,20)[0]
    if source[:8]!=b'MDFNSVST' or len(source)-start!=20000*11:
        raise ValueError('Expected two controller polls per frame')
    target.mkdir(parents=True,exist_ok=True)
    for name,(t,inputs,end) in REVERSE.items():
        movie=bytearray(source)
        for duration,key in inputs:
            for poll in range(2*t,2*(t+duration)):
                movie[start+11*poll+1]=key
            t+=duration
        (target/(name+'.mcm')).write_bytes(movie)
        print(name,end,'frames')


def reverse_checks(out):
    # Track the spawn index ($23C0), not the slot: a free slot can be reused.
    for name,index,spawn,first,back in [
            ('back30a',12,392,2540,2620), ('back30c',13,440,2662,2884),
            ('back30c',12,392,2540,2916), ('back30e',15,1192,3008,3168),
            ('back30j',13,440,2325,2567)]:
        with (D/name/'live.bin').open('rb') as f:
            for n in range(first-1,back+2):
                a=ram(f,n)
                camera=struct.unpack_from('<H',a,0x9e6)[0]//16
                slots=[i for i in range(10) if a[0x3d9+i]&128 and a[0x3c0+i]==index]
                assert len(slots)==int(n<first or n>=back), (name,n,slots)
                if n<first:
                    slot=slots[0]
                if n<=first:
                    x,y,*_=actor(a,slot)
                    print(3,n,camera,x,y//2,int(n==first),0,0,0,file=out)
                elif n<=back:
                    print(2,n,camera,spawn,int(bool(slots)),0,0,0,0,file=out)
                if n>=back:
                    x,_,vx,*_=actor(a,slots[0])
                    direction=1 if coord(a,0x568)//16>spawn else -1
                    assert x==spawn+(n-back)*direction and vx==direction%256, (name,n,x,vx)


def write(folder,reverse=False):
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
    if(reset==3) {
      ++total;
      if(beetle_outside(xx,yy,px)!=vx) { ++errors; printf("exit mismatch %d at %d\n",xx,n); }
      continue;
    }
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
        # Boundary samples from PCE $55F4 (spawn) and $5BF7 (release).
        for spawn in (392,440,1192,1336):
            for offset,active in [(-56,0),(-55,1),(-24,1),(-23,0),(264,0),(265,1),(296,1),(297,0)]:
                print(2,0,spawn-offset,spawn,active,0,0,0,0,file=out)
        for dx,release in [(-65,1),(-64,0),(319,0),(320,1)]:
            print(3,0,500,500+dx,192,release,0,0,0,file=out)
        if reverse:
            reverse_checks(out)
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
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movies',type=Path,help='Write reverse controller movies and exit')
    parser.add_argument('--reverse',action='store_true',help='Also check back30a/c/e/j captures')
    args=parser.parse_args()
    if args.movies:
        reverse_movies(args.movies)
    else:
        write(D/'beetle_check',args.reverse)
