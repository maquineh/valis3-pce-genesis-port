"""Regression checks for the Stage 1 Genesis pattern and the reused shot tiles."""
from pathlib import Path
import os
import struct
import subprocess
import tempfile

GAME = Path(__file__).resolve().parents[1] / 'game'


def check_art():
    data = (GAME / 'res/gfx/city_boss.bin').read_bytes()
    columns, count = struct.unpack_from('>2H', data)
    poses = 134 + count*32 + 256 + 64*56 + columns*58
    assert count <= 640  # legacy link tile comes after the arena patterns
    volley = poses + struct.unpack_from('>H', data, poses + 28*2)[0]
    assert struct.unpack_from('>H', data, volley)[0] >= 2
    for i in range(2):
        attr, shape = struct.unpack_from('>HH', data, volley+6+8*i)
        assert (attr, shape) == (0xa000 | (616+4*i), 5)
    pal = (GAME / 'res/gfx/stage1a_roof_boss_pal.bin').read_bytes()
    assert data[40:70] == pal[2:32]


def check_pattern():
    # Room 25 on the US cart, player to the right. The actor resumes on
    # frame 1095. Use different rendering cadences with one simulation clock.
    code = r"""
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
typedef uint8_t u8;
typedef int8_t s8;
typedef uint16_t u16;
typedef int16_t s16;
typedef int32_t s32;
#define VDP_REG_AUTOINC 0
#define VRAM_W 0
#define to_vdp_addr(a) (a)
static uint32_t vdp_ctrl_16,vdp_ctrl_32,vdp_data_32;
#include "stage1_boss.h"
static void check(int pal) {
  const int starts[]={1201,1490,1746,2002,2291,2580,2836,3092};
  int f=1095, next=0, phase=0, shots=0;
  demon_reset();
  while (f<3198) {
    phase+=pal ? 6 : 5;
    while (phase>=5) {
      phase-=5;
      ++f;
      demon_move_shots();
      demon_step(f<1631 ? 240 : 16,192);
      if (!demon.tick && (demon.state==DEMON_RISE || demon.state==DEMON_WINDUP)) {
        assert(next<8 && starts[next]==f);
        assert(demon.state==((next%4==0 || next%4==3) ? DEMON_RISE : DEMON_WINDUP));
        ++next;
      }
      if (f==1234) assert(demon.x==158 && demon.y8==601 && demon.state==DEMON_FAN);
      if (f==1235) assert(demon.x==157);
      if (f>=1248 && f<=1272 && (f-1248)%6==0) {
        DemonShot *p=&demon.shot[shots++];
        assert(p->age==1 && p->x==181*1024 && p->y==67*1024);
        assert(p->dx>0 && (shots==1 || p->dy>(-1024) && p->dy<(p-1)->dy));
      }
      if (f==1282) assert(demon.state==DEMON_IDLE);
      if (f==1522) assert(demon.x==125 && demon.state==DEMON_CHAIN);
      if (f==1549) assert(demon.length==162 && demon_tip()==287);
      if (f==1550) assert(demon.length==160);
      if (f==1631) assert(demon.state==DEMON_IDLE && !demon.length);
      if (f==1805) assert(demon.length==162 && demon_tip()==-5);
      if (demon.state==DEMON_CHAIN) {
        assert(demon_link_x(0)==demon.x && demon_link_x(11)==demon_tip());
        assert(demon.length<=162);
      }
    }
  }
  assert(next==8 && shots==5);
}
int main(void) {
  check(0);
  check(1);
  demon_reset();
  demon_launch(0,40,192);
  assert(demon.shot[0].dx<0);
  for(int i=0;i<192;i++) demon_move_shots();
  assert(!demon.shot[0].age);
  puts("PASS: Genesis timing, five-shot fan, chain in both directions, PAL and NTSC");
  return 0;
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path/'boss.c').write_text(code)
        src = str(GAME/'src')
        cmd = (['cl','/nologo','/std:c11','/I'+src,'boss.c'] if os.name=='nt' else
               ['cc','-std=c11','-I',src,'boss.c','-o','boss'])
        subprocess.run(cmd, cwd=path, check=True)
        subprocess.run([str(path/('boss.exe' if os.name=='nt' else 'boss'))],
                       cwd=path, check=True)


if __name__ == '__main__':
    check_art()
    check_pattern()
