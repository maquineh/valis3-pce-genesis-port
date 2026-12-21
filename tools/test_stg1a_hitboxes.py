"""Host-side checks of STG1A's C collision routines against PCE collision tables."""
from pathlib import Path
import subprocess
import tempfile

SRC = Path(__file__).resolve().parents[1] / 'game/src'


def section(file, first, last):
    text = (SRC / file).read_text()
    start = text.index(first)
    return text[start:text.index(last, start)]


def main():
    source = """
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef int16_t s16;
typedef int8_t s8;
typedef uint8_t u8;
typedef uint16_t u16;
enum {PAD_LEFT=1,PAD_RIGHT=2};
#include "stage1a_combat.h"
const u8 res_roof_floor[256]={0};
static Stage1AWave stage1a_wave, previous_wave;
typedef struct { s16 x,y; u16 age,hp,hit; } RoofActor;
static RoofActor roof_boss;
static s16 roof_boss_q4;
static u8 roof_invul;
static struct {u8 power;} campaign_items={1};
#define engine_audio_command(a,b) ((void)0)
"""
    source += section('stage1a_party.h', 'enum { YUKO', 'static const u8 *party_pose')
    source += section('stage1a_party.h', 'static void party_attack', 'static u8 party_step')
    source += section('stage1a_roof.h', 'static u8 roof_hit(', 'static u8 roof_step(')
    source += r"""
int main(void) {
  /* Native slots 9, 7, 16. Columns: contact offset and radii,
     attack target offset and radii. */
  const int target[][6]={{12,12,10,12,12,10},{24,12,22,24,12,22},{36,16,28,40,10,24}};
  const int attack[][2]={{2,22},{28,20},{4,6}};
  int tested=0;
  for(int enemy=0;enemy<3;enemy++){
    const int *r=target[enemy];
    RoofActor local, *e=enemy==2?&roof_boss:&local;
    for(int pose=0;pose<3;pose++){
      int centre=pose==0?24:pose==1?16:8;
      int radius=pose==0?22:pose==1?14:8;
      for(int dx=-22;dx<=22;dx++) for(int dy=-65;dy<=65;dy++){
        *e=(RoofActor){500,192,1,80,0};
        roof_boss_q4=500*16;
        roof_invul=0;
        u8 hp=24;
        int hit=roof_hit(e,500+dx,192-r[0]+centre+dy,pose==2,pose==1,enemy==1,0,&hp);
        int expected=dx>=-r[1]-3 && dx<=r[1]+3 && dy>=-r[2]-radius && dy<=r[2]+radius;
        assert(hit==expected);
        assert(hp==24-(expected && pose!=2?(enemy==0?2:3):0));
        tested++;
      }
    }
    for(hero=0;hero<3;hero++) for(int axis=0;axis<2;axis++)
    for(int sign=-1;sign<=1;sign+=2) for(int n=-2;n<=1;n++){
      int q=hero==VALNA?1:16;
      int delta=sign*((r[4+axis]+attack[hero][axis]+1)*16+n*q);
      int x=500*16+(axis?0:delta), y=(192-r[3])*16+(axis?delta:0);
      stage1a_wave=(Stage1AWave){.x=x/16,.y=y/16,.ticks=1,.damage=3};
      bolts[0]=(PartyShot){x,y,0,0,1,3};
      *e=(RoofActor){500,192,1,80,0};
      roof_boss_q4=500*16;
      u8 hp=24;
      assert(roof_hit(e,100,208,0,0,enemy==1,0,&hp)==(n<0));
      assert(e->hp==(n<0?77:80));
      stage1a_wave.ticks=bolts[0].ticks=0;
      tested++;
    }
  }
  /* Spawn attacks on both sides. Test release in each stance against
     the actual target centre, including low bolts below the boss. */
  for(int enemy=0;enemy<3;enemy++) for(hero=0;hero<3;hero++)
  for(int pose=0;pose<3;pose++) for(int flip=0;flip<=1;flip++){
    int feet=pose==2?176:208;
    int low=pose==1;
    int offset=hero==CHAM?44:16;
    int x=500+(flip?offset:-offset);
    stage1a_wave=(Stage1AWave){0};
    for(int i=0;i<6;i++) bolts[i].ticks=0;
    if(hero==YUKO) stage1a_wave_start(&stage1a_wave,x,feet,flip,0,1);
    else party_attack(hero==CHAM?(pose?14:12):1,x,feet,flip,low,pose!=2);
    int centre=feet-(hero==YUKO?20:hero==CHAM?(low?17:pose==2?33:27):low?16:32);
    int distance=centre-(192-target[enemy][3]);
    int limit=target[enemy][5]+attack[hero][1];
    RoofActor local,*e=enemy==2?&roof_boss:&local;
    *e=(RoofActor){500,192,1,80,0};
    roof_boss_q4=500*16;
    u8 hp=24;
    assert(roof_hit(e,100,feet,0,low,enemy==1,0,&hp)==
           (distance>=-limit && distance<=limit));
    tested++;
  }
  /* A second bolt may connect after 10 updates, not 18. A held
     whip is still one attack even if its animation overlaps recovery. */
  for(hero=CHAM;hero<=VALNA;hero++){
    roof_boss=(RoofActor){500,192,1,80,0};
    roof_boss_q4=500*16;
    stage1a_wave=(Stage1AWave){.x=500,.y=152,.ticks=12,.damage=3};
    bolts[0]=(PartyShot){8000,2432,0,0,25,2};
    bolts[1]=bolts[0];
    u8 hp=24;
    for(int t=0;t<=11;t++){
      int hit=roof_hit(&roof_boss,100,208,0,0,0,0,&hp);
      assert(hit==(t==0 || (hero==VALNA && t==10)));
      tested++;
    }
    assert(roof_boss.hp==(hero==CHAM?77:76));
  }
  printf("%d boundary cases passed\n",tested);
}
"""
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/'boxes'
        subprocess.run(['cc','-std=c99','-I',str(SRC),'-x','c','-','-o',str(exe)],
                       input=source,text=True,check=True)
        subprocess.run([str(exe)],check=True)


if __name__ == '__main__':
    main()
