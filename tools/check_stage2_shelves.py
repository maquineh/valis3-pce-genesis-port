"""Compare compiled STG2A support functions to probe_stage2_shelves.py output."""
import ast
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from probe_stage2_shelves import CASES


def harness():
    coast=Path('game/src/coast_full.h').read_text()
    falls=Path('game/src/stage2a2_state.c').read_text()
    yield """#include <stdio.h>
typedef unsigned short u16;
typedef unsigned char u8;
typedef short s16;
int crest;
"""
    for name,n,order in [('coast_full',6272,'>'),('falls',15360,'<')]:
        data=Path('game/res/gfx/'+name+'.bin').read_bytes()
        words=struct.unpack_from(order+str(n)+'H',data)
        yield 'u16 '+name+'[]={'+','.join(map(str,words))+'};'
    yield coast[coast.index('static u16 coast_support'):coast.index('static void coast_move')]
    yield falls[falls.index('static u16 falls_support'):falls.index('static void stream_row')]
    yield """int main(void) {
      int room,x,lo,hi,expected,count=0,errors=0;
      while (scanf("%d%d%d%d%d",&room,&x,&lo,&hi,&expected)==5) {
        int got=room?falls_support(x,lo,hi,1):coast_landing(x,lo,hi);
        count++;
        if (got!=expected) {
          printf("room %d x %d range %d..%d expected %d got %d\\n",room,x,lo,hi,expected,got);
          errors++;
        }
      }
      printf("%d checks, %d differences\\n",count,errors);
      return errors!=0;
    }"""


def main(path):
    probes=dict(ast.literal_eval(line) for line in path.read_text().splitlines())
    tests=[]
    for job,hi in CASES:
        room,start,end,lo,step=job
        xs=[]
        for left,right,h in probes[job]:
            for x in range(left,right+1,step):
                xs.append(x)
                tests.append((room,x,lo,hi,h or 0))
                if h:
                    tests.extend([(room,x,h,h,h),(room,x,lo,h-1,0)])
        assert xs==list(range(start,end,step))
    with TemporaryDirectory() as folder:
        Path(folder,'test.c').write_text('\n'.join(harness()))
        cmd=['cl','/nologo','/std:c11','test.c'] if os.name=='nt' else ['cc','test.c','-o','test']
        subprocess.run(cmd,cwd=folder,check=True)
        exe=Path(folder,'test.exe' if os.name=='nt' else 'test')
        subprocess.run([exe],input=''.join('%d %d %d %d %d\n'%t for t in tests),text=True,check=True)
    print(sum(len(range(a,b,k)) for _,a,b,_,k in probes),'native drops')


if __name__=='__main__':
    main(Path(sys.argv[1]))
