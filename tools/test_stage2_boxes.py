"""Check all coast and falls enemy slots against the PCE STG2A initializer."""
import os
from pathlib import Path
import subprocess
import tempfile

from probe_phase2 import capture
from probe_castle_actors import call, write_work, signed8

SRC = Path(__file__).resolve().parents[1]/'game/src'


def native():
    e = capture((344, 0, 1, 0))
    assert list(e.cpu.mpr)[4:7] == [0x82, 0x85, 0x83]
    boxes = {}
    for record in range(12, 60):
        kind = e.read(0xa9dc+record) & 63
        if not kind:
            continue
        for i in range(24):
            write_work(e, 0x23d9+i, 0)
        e.cpu.x, e.cpu.y = 9, record
        call(e, 0x56d2)
        assert e.read(0x29ce+9) == kind
        row = [signed8(e.read(a+9)) for a in
               (0x2618, 0x2631, 0x264a, 0x2663, 0x267c, 0x2695, 0x26ae, 0x26c7, 0x272b)]
        assert boxes.setdefault(kind, row) == row
    assert set(boxes) == {3, 4, 5, 6, 7}
    return boxes


def main():
    boxes = native()
    with tempfile.TemporaryDirectory() as folder:
        for room, slots in [('COAST_WORLD', [3]+[4]*6+[5]*5),
                            ('WATERFALL_ROOM', [5, 3]+[5]*10+[4]*2+
                             [7 if (0x12e1 >> i)&1 else 6 for i in range(14)])]:
            rows = []
            for kind in slots:
                rows.append('{' + ','.join(map(str, [kind]+boxes[kind])) + '}')
            code = '#define '+room+'\n#define STAGE_ENEMY_MAX '+str(len(rows))+'\n'
            code += 'static const int ref[][10]={'+','.join(rows)+'};\n'
            code += r"""
#include <assert.h>
#include <stdio.h>
#include "stage_combat.h"
int main(void) {
  int checks=0;
  StageEnemy actors[STAGE_ENEMY_MAX]={0};
  for (int i=0;i<STAGE_ENEMY_MAX;i++) {
    const int *r=ref[i];
    int base=r[0]==4 ? 120 : 16;
    StageEnemy *e=actors+i;
    e->x=192; e->y=200-base;
    for(int mode=0;mode<3;mode++){
      int wave=mode==2, offset=wave?5:1;
      int rx=r[offset+3]+(wave?2:3), ry=r[offset+2]+(mode==1?8:22);
      for(int axis=0;axis<2;axis++) for(int side=-1;side<=1;side+=2)
        for(int beyond=-1;beyond<=1;beyond++){
          int x=200+r[offset+1]+(axis?0:side*(rx+beyond));
          int y=200+r[offset]+(axis?side*(ry+beyond):0);
          StageCombat c={24};
          StageSlideMask mask=0;
          e->alive=1; e->hp=12; e->hit_flash=0;
          if(wave) assert(ascent_target(i,e,x,y,2,22)==(beyond<=0));
          else if(mode==1) {
            stage_combat_slide_power(&c,actors,x-8,y-8,&mask,1);
            assert(e->hp==(beyond<=0?9:12));
          } else {
            stage_combat_step_tuned(&c,actors,0,x-8,y+8,0,0,0,0,(StageAttackStyle){0});
            assert(c.hp==24-(beyond<=0?r[9]:0));
          }
          e->alive=0;
          checks++;
        }
    }
  }
  printf("%d boundary checks passed\n",checks);
}
"""
            path = Path(folder)/'boxes.c'
            path.write_text(code)
            if os.name == 'nt':
                cmd = ['cl', '/nologo', '/std:c11', '/I'+str(SRC), 'boxes.c']
            else:
                cmd = ['cc', '-std=c11', '-I'+str(SRC), 'boxes.c', '-o', 'boxes']
            subprocess.run(cmd, cwd=folder, check=True)
            subprocess.run([str(Path(folder)/('boxes.exe' if os.name=='nt' else 'boxes'))],
                           cwd=folder, check=True)


if __name__ == '__main__':
    main()
