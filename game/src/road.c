/* STG3B: Nirvana Road and the trial above the bridge. */
#include "shared.h"
#define STAGE_WIDE_SLIDE
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 10
#define GUARDS 9
#define ROAD_WORLD
static unsigned char trial;
#include "stage_combat.h"
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include "compact_heart.h"
#include <system.h>
#include <types.h>
#include "phase2_actor.h"
#include "story_font.h"

extern u8 next_module;
extern const u16 road_map[];
extern u8 road_sprites[];
enum { HERO=384, SENTRY=576, STATUE=704, GIRL=736, SAGE=768,
       HEART=908, FONT=1000, GATE=FILE_TRIAL_MMD };
#define FRONT (road_map+65+384*16)
#define REAR (FRONT+480*64)
#define HALL (REAR+256*64)

StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[STAGE_ENEMY_MAX];
static u8 guard_tick[STAGE_ENEMY_MAX],guard_pose[STAGE_ENEMY_MAX];
static s16 guard_y2[STAGE_ENEMY_MAX];
static u16 camera_x,camera_y,last_a,last_b,width;
static u8 hold,tick,pose,events,talking,dialog,pan;
static u16 delay;
static u8 cleared,spawn_clock,burst[2];
static u16 ascent;

static u16 floor_at(u16 x)
{
  if (trial) return 448;
  if (x<=336) return 2000;
  if (x>=3440) return 448;
  return 2000-((x-336)>>1);
}

static void column(const u16 *map,u16 base,u16 x)
{
  vdp_ctrl_32=to_vdp_addr(base+2*(x&63))|VRAM_W;
  const u16 *src=map+64*x;
  for (u8 y=0;y<64;++y) vdp_data_16=*src++;
}

static void stream(const u16 *map,u16 base,u16 x,u16 *last,u16 count)
{
  if (*last==x) return;
  if (*last+1==x) {
    if (x+32<count) column(map,base,x+32);
  } else if (x+1==*last) column(map,base,x);
  else for (u16 i=x;i<=x+32 && i<count;++i) column(map,base,i);
  *last=x;
}

static void scroll(void)
{
  camera_x=stage_player.x>120?stage_player.x-120:0;
  if (camera_x>width-256) camera_x=width-256;
  if (!trial) camera_y=floor_at(camera_x+128)-160;
  else camera_y=pan?ascent>>2:talking?0:288;
  if (camera_y>1824) camera_y=1824;
  vdp_ctrl_16=VDP_REG_AUTOINC|128;
  stream(trial?(pan || talking?HALL:FRONT+448*64):FRONT,BIOS_VDP_DEFAULT_PLANEA,camera_x/8,&last_a,width/8);
  if (!trial || (!pan && !talking)) stream(trial?REAR+224*64:REAR,BIOS_VDP_DEFAULT_PLANEB,camera_x/16,&last_b,trial?32:256);
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=-camera_x;
  vdp_data_16=-(camera_x>>1);
  if (!trial) {
    static const u16 sky[]={0xe84,0xc84,0xa62,0x842,0x642,0x420,0x200,0};
    u16 shade=camera_x<2624?0:(camera_x-2624)>>7;
    vdp_ctrl_32=to_vdp_addr(34)|CRAM_W;
    vdp_data_16=sky[shade];
  }
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y&511;
  vdp_data_16=(camera_y>>1)&511;
}

/* English adaptations of the four passages in sector 504, near +$0AA0. */
static const char *const lines[][3]={
  {"STATUE","MY MASTER KNOWS WHY YOU CAME.","FOLLOW THE NIRVANA ROAD."},
  {"APPARITION","WHAT DRIVES YOU?",""},
  {"YUKO","JUSTICE. THE PRAYERS OF THE","WEAK. THE DUTY OF THE STRONG."},
  {"APPARITION","WHAT DO YOU SEEK?",""},
  {"YUKO","TRUTH. A LIGHT IN THE DARK.","THE FOUNDATION OF PEACE."},
  {"NIZETTI","YOU STILL NEED COURAGE.","SHOW ME YOUR COURAGE!"},
  {"NIZETTI","THIS LAST TEST IS ONLY THE","PRELUDE TO YOUR DESTINY."},
  {"YUKO","...REIKO?",""},
  {"YUKO","LADY VALIA...",""}
};

static void show(u8 id)
{
  dialog=id; talking=1;
  stage_combat.attack_flash=0;
#ifdef VALIS3_PAL
  delay=150;
#else
  delay=180;
#endif
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
  for (u8 y=0;y<7;++y) {
    const char *line=y&1?lines[id][y>>1]:"";
    for (u8 x=0;x<32;++x) {
      u8 c=x>=2 && *line?*line++:' ';
      vdp_data_16=0xe000|(FONT+c-' ');
    }
  }
  /* Reveal the completed window at the start of the next blank. */
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
}

static void conversation(void)
{
  if (--delay && !(bios_joy1_hit&PAD_START)) return;
  if (dialog==1 || dialog==3 || dialog==5) { show(dialog+1); return; }
  if (dialog==2 || dialog==4) { show(dialog==2?7:8); return; }
  vdp_ctrl_16=VDP_REG_WIN_VPOS;
  talking=0;
}

#include "aim_angle.h"
#include "stage_random.h"
static u16 mirror_seed;
static u16 mirror_delay, face_tile;
static u8 pause_turn,rotation, turns, waiting, loaded_face;
static s16 mirror_vx,mirror_vy;

/* $7307 / $76FF spawn template 1 ahead of the camera on pages 3..11.
 * $916E dispatches to $8849. Keep fractional coordinates in left/right. */
static void pursue(void)
{
  static const s8 wave[]={0,4,8,11,12,11,8,4,0,-4,-8,-11,-12,-11,-8,-4};
  StageEnemy *e=&enemies[9];
  if (mirror_delay) --mirror_delay;
  /* $7307 draws before $773B tests the cooldown, even on frames
   * when there is no free spawn. $9DD2 returns the high product byte. */
  u8 in_range=camera_x>=768 && camera_x<3072;
  u8 row=in_range?(stage_random(&mirror_seed)*6)>>8:0;
  if (!e->alive && !mirror_delay && in_range) {
    u16 x=(camera_x&~15)+320;
    u16 y=(camera_y&~15)+32+16*row;
    *e=(StageEnemy){x-8,y-16,0,0,8,1,0,0};
    mirror_delay=360;
    waiting=1; pause_turn=30;
    turns=rotation=0;
  }
  if (!e->alive || e->hit_flash) return;
  s16 dx=stage_player.x-e->x,dy=stage_player.y-e->y;
  if (dx>192 || dx< -224 || dy>256 || dy< -256) { waiting=0; e->alive=0; return; }
  if (waiting && (dx< -80 || dx>=80)) return;
  if (!turns) {
    u8 angle=tower_angle(dx*16-e->left,dy*16-e->right);
    if (!(angle&7)) ++angle;
    else if ((angle&7)==7) --angle;
    angle=((angle+1)>>1)&15;
    mirror_vx=wave[angle];
    mirror_vy=wave[(angle+12)&15];
    turns=30;
    waiting=0;
  }
  if (rotation==26) rotation=0;
  pose=road_sprites[681*32+rotation++];
  if (!pause_turn || pause_turn==30) {
    e->left+=mirror_vx;
    e->right+=mirror_vy;
    e->x+=e->left>>4;
    e->y+=e->right>>4;
    e->left&=15;
    e->right&=15;
  }
  if (pause_turn) --pause_turn;
  --turns;
}

static void encounters(void)
{
  /* STG3B records 13..21, template 3. The sloping surface supplies
   * the exact foot height between adjacent 16-pixel map cells. */
  static const u8 cells[]={52,76,88,115,119,172,188,196,216};
  static const u8 rows[]={103,91,84,74,73,43,35,31,23};
  for (u8 i=0;i<GUARDS;++i) {
    s16 x=cells[i]*16;
    enemies[i]=(StageEnemy){x,floor_at(x+8)-16,x-88,x+56,6,!trial,0,0};
    guard_y2[i]=(rows[i]+1)*32;
    guard_tick[i]=guard_pose[i]=0;
  }
  if (trial) {
    enemies[0]=(StageEnemy){0};
    enemies[1]=(StageEnemy){0};
  }
  burst[0]=burst[1]=0;
  cleared=spawn_clock=0;
  enemies[9].alive=0;
  waiting=0;
  mirror_seed=0x7a16;
  mirror_delay=0;
  loaded_face=255;
  face_tile=800;
  tick=pose=0;
}

static void reset(void)
{
  u16 x=120;
  stage_player=(StagePhysics){x,floor_at(x+8)-16,0,1,0,0,0};
  stage_combat_init(&stage_combat,enemies,0,0,0,0,0,0,0,0);
  stage_combat.hp=campaign_items.hp;
  stage_combat.invulnerable=45;
  hold=0;
  last_a=last_b=999;
  encounters();
}

static void load(void)
{
  trial=next_module==GATE;
  width=trial?256:3840;
  pan=0;
  events=talking=0;

  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(road_map+65),384*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(HERO*32),road_sprites,525*16);
  load_compact_heart(HEART);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  if (trial)
    bios_dma_xfer_word_ram(to_vdp_addr(SENTRY*32),road_sprites+681*32+30,308*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u8 i=0;i<sizeof(caption_font)/8;++i) {
    vdp_ctrl_32=to_vdp_addr((FONT+i)*32)|VRAM_W;
    for (u8 y=0;y<8;++y) {
      u32 pixels=0;
      for (u8 x=0;x<8;++x)
        pixels=(pixels<<4)|((caption_font[i][y]&(64>>x))?15:14);
      vdp_data_32=pixels;
    }
  }
  if (trial) bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB)|VRAM_W,63,63,0);
  reset();
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16) reset();
    else {
      stage_player.y=floor_at(stage_player.x+8)-16;
      if (!trial) events=stage_player.x>2624?3:stage_player.x>1344?2:stage_player.x>192?1:0;
    }
  }
  stage_items_begin(FILE_STAGE3B_MMD,&stage_combat.hp);
  stage_items_upload();
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
  s16 x=p->x;
  if ((bios_joy1_hold&PAD_DOWN) && (bios_joy1_hit&PAD_B))
    stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    --p->slide_timer;
    x+=p->slide_dir?3:-3;
  } else {
    if (bios_joy1_hold&PAD_RIGHT) x+=2;
    if (bios_joy1_hold&PAD_LEFT) x-=2;
    if (p->grounded && (bios_joy1_hit&PAD_B)) hold=14;
  }
  if (x<0) x=0;
  if (x>width-16) x=width-16;
  p->x=x;
  u16 floor=floor_at(x+8);
  if (hold && (bios_joy1_hold&PAD_B)) {
    --hold; p->grounded=0; p->vy=-18;
  } else hold=0;
  if (p->vy<24) p->vy+=2;
  p->y+=p->vy/4;
  if (p->grounded || p->y+16>=floor) {
    p->y=floor-16; p->grounded=1; p->vy=0;
  }
}

static void damage(u8 amount)
{
  if (stage_combat.invulnerable || stage_player.slide_timer) return;
  stage_combat.hp=stage_combat.hp>amount?stage_combat.hp-amount:0;
  stage_combat.invulnerable=72;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}

static void challenge(u8 index)
{
  StageEnemy *e=&enemies[index];
  s16 dx=stage_player.x-e->x;
  if (!e->alive || e->hit_flash) return;
  if (guard_pose[index]<2 && (dx>160 || dx < -160)) return;
  {
    /* STG3B $9188. Fall from the record, then launch at two pixels
     * per update. $280C counts 90 ticks from takeoff, not landing. */
    static const u8 fall[]={34,34,41,15,9,34,34,34,28};
    u8 t=guard_tick[index];
    u8 delay_ticks=fall[index];
    s16 y=guard_y2[index];
    if (t<delay_ticks) {
      y+=t<4?t+1:5;
      guard_pose[index]=1;
    } else {
      u8 age=t-delay_ticks;
      if (!age) {
        e->direction=dx>=0;
        y=2*floor_at(e->x+8);
        /* The slope repeats every 32 pixels. STG3B floor probes at
         * each even launch center give different flight times uphill
         * and downhill, including when a guard reverses after landing. */
        static const u8 uphill[]={27,27,27,28,28,29,29,29,30,30,30,29,28,27,26,26};
        static const u8 downhill[]={65,65,66,66,60,61,61,61,62,62,63,63,63,64,64,65};
        u8 cell=((e->x+8)&31)>>1;
        e->right=e->direction?(e->x>=3440?42:uphill[cell]):
                 e->x>=3440?55:downhill[cell];
      }
      if (age<e->right) {
        if (age) y+=age<16?(s16)age-16:age<20?age-15:5;
        e->x+=e->direction?2:-2;
        if (e->x<0) e->x=0;
        if (e->x>3824) e->x=3824;
        guard_pose[index]=age<4?2:age<13?3:4;
      } else {
        y=2*floor_at(e->x+8);
        guard_pose[index]=1;
      }
    }
    guard_y2[index]=y;
    e->y=(y>>1)-16;
    guard_tick[index]=t==delay_ticks+89?delay_ticks:t+1;
    if (guard_pose[index]==4) {
      s16 dy=e->y-stage_player.y;
      if (dx>=-32 && dx<=32 && dy>=-20 && dy<=24) damage(3);
    }
  }
}

/* STG3B $736C/$73E5. The trial runs on the last road page. */
static void trial_step(void)
{
  ++tick;
  /* $C7EE starts effect $25. $C1DC counts the defeated guard only
   * after the five frames finish and frees the slot on that update. */
  for (u8 i=0;i<2;++i)
    if (burst[i] && !--burst[i]) ++cleared;
  if (cleared>=16) return;
  if (spawn_clock<180) ++spawn_clock;
  if (spawn_clock==180 && ((!enemies[0].alive && !burst[0]) ||
                           (!enemies[1].alive && !burst[1]))) {
    u8 i=enemies[0].alive || burst[0];
    u16 x=32+32*((stage_random(&mirror_seed)*6)>>8);
    enemies[i]=(StageEnemy){x-8,432,x*2,0,12,1,stage_player.x+8>=x,0};
    guard_tick[i]=guard_pose[i]=0;
    spawn_clock=0;
  }
  for (u8 i=0;i<2;++i) {
    StageEnemy *e=enemies+i;
    if (!e->alive || e->hit_flash) continue;
    u8 t=guard_tick[i];
    s16 dx=stage_player.x-e->x;
    if (!t && (dx< -64 || dx>=64)) continue;
    /* Only the initial approach requires proximity. Once the sword
     * animation finishes, $9007 restarts the 120-tick walk immediately. */
    if (t==163) t=0;
    if (e->right) {
      if (--e->right) {
        guard_pose[i]=e->right>64?5:6;
        continue;
      }
      t=90;
    } else if (t>=60 && t<120 && (bios_joy1_hit&(PAD_A|PAD_C)) && !(stage_random(&mirror_seed)&0x22)) {
      e->right=68;
      guard_pose[i]=5;
      continue;
    }
    if (t<120) {
      if (!t || !(tick&15)) e->direction=dx>=0;
      if (t) {
        e->left+=e->direction?1:-1;
        if (e->left<32) e->left=32;
        if (e->left>480) e->left=480;
        e->x=(e->left>>1)-8;
      }
      u8 phase=t;
      while (phase>=52) phase-=52;
      guard_pose[i]=phase<16?0:phase<26?1:phase<42?2:1;
    } else {
      guard_pose[i]=t<131?3:4;
      if (t>=131 && (e->direction?dx:-dx)>=0 && (e->direction?dx:-dx)<48 &&
          stage_player.y>=396) damage(4);
    }
    guard_tick[i]=t+1;
  }
}

static void input(void)
{
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!stage_items_lose_life()) return;
    reset();
  }
  move();
  if (!trial && stage_player.grounded && events<3) {
    static const u16 trigger[]={192,1344,2624};
    if (stage_player.x>=trigger[events]) {
      show(events?events*2-1:0); ++events;
      return;
    }
  }
  if (trial && cleared>=16) return;
  if (trial) trial_step();
  else {
    pursue();
    for (u8 i=0;i<GUARDS;++i) challenge(i);
  }
  u8 living=0;
  if (trial) {
    for (u8 i=0;i<2;++i) {
      if (enemies[i].right) enemies[i].alive=0;
      if (enemies[i].alive) living|=1<<i;
    }
  }
  if (!trial && waiting) enemies[9].alive=0;
  stage_items_attack(&stage_combat,enemies,(bios_joy1_hit&(PAD_A|PAD_C))!=0,
                     stage_player.x,stage_player.y,120,0,0,stage_player.slide_timer!=0);
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                             &stage_player.slide_hit,campaign_items.power);
  if (!trial && waiting) enemies[9].alive=1;
  if (trial) {
    for (u8 i=0;i<2;++i) {
      if (enemies[i].right) enemies[i].alive=1;
      else if ((living&(1<<i)) && !enemies[i].alive) burst[i]=23;
    }
  }
}

static void narrow(u8 slot,u16 tile,s16 x,s16 feet,u8 w,u8 h,u8 flip)
{
  for (u8 row=0;row<2;++row) {
    bios_sprlist[slot].pos_x=128+x;
    bios_sprlist[slot].pos_y=128+feet-h*8+row*32;
    bios_sprlist[slot].tile=tile+row*4*w;
    bios_sprlist[slot].width=w-1;
    bios_sprlist[slot].height=row?h-5:3;
    bios_sprlist[slot].palette=2;
    bios_sprlist[slot].priority=1;
    bios_sprlist[slot].h_flip=flip;
    bios_sprlist[slot].v_flip=0;
    ++slot;
  }
}

static void draw(u16 previous)
{
  u8 flip=!stage_combat.facing;
  u8 frame=previous==stage_player.x?0:1+((stage_player.x>>4)&1);
  if (stage_combat.attack_flash || stage_player.slide_timer) frame=3;
  if (talking) frame=0;
  draw_actor(0,HERO+frame*48,stage_player.x-camera_x-(flip?40:8),
             stage_player.y-camera_y-(stage_player.slide_timer?24:32),64,48,3,flip,
             !pan && !(trial && talking) && !stage_combat.game_over && (talking || !(stage_combat.invulnerable&4)),14);
  for (u8 slot=4;slot<=14;++slot) {
    bios_sprlist[slot].pos_x=bios_sprlist[slot].pos_y=0;
    bios_sprlist[slot].next=slot==14?0:slot+1;
  }
  u8 base=4;
  if (!trial && !talking && enemies[9].alive && !waiting && !(enemies[9].hit_flash&1)) {
    s16 x=enemies[9].x+8-camera_x,y=enemies[9].y+16-camera_y;
    if (x>=-24 && x<280 && y>=0 && y<272) {
      static const u16 offsets[]={525,561,597,621,633,645,416,440,657,476,488,500};
      static const u8 widths[]={6,6,4,2,2,2,4,6,4,2,2,4};
      u8 w=widths[pose];
      if (loaded_face!=pose) {
        /* The BIOS publishes the new SAT on the next VBlank. Leave its
         * current face intact while the next one loads. Road-only slots
         * 800..835 and 910..945 are clear of both NPCs and pickups. */
        face_tile=face_tile==800?910:800;
        bios_dma_xfer_word_ram(to_vdp_addr(face_tile*32),road_sprites+offsets[pose]*32,w*96);
        asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
        loaded_face=pose;
      }
      if (w==6) draw_actor(4,face_tile,x-24,y-48,48,48,2,0,1,14);
      else narrow(4,face_tile,x-w*4-(pose>=9),y,w,6,0);
      base=w==6?8:6;
    }
  }
  for (u8 j=0;j<(trial?2:GUARDS) && base<12;++j) {
    StageEnemy *e=&enemies[j];
    s16 x=e->x-camera_x+8,y=e->y-camera_y+16;
    if (trial && !pan && !talking && burst[j]) {
      u8 left=burst[j];
      u8 f=left>20?0:left>15?1:left>10?2:left>5?3:4;
      narrow(base,SENTRY+208+20*f,x-16,y,4,5,0);
      bios_sprlist[base].palette=3;
      bios_sprlist[base+1].palette=3;
      base+=2;
      continue;
    }
    if (!pan && !talking && e->alive && !(e->hit_flash&1) && x>=-32 && x<=288) {
      if (trial) {
        static const u8 tiles[]={0,24,48,72,104,160,184};
        u8 f=guard_pose[j];
        if (f==4) {
          draw_actor(base,SENTRY+104,x-(e->direction?16:48),y-48,64,56,2,!e->direction,1,14);
          base+=2;
        } else narrow(base,SENTRY+tiles[f],x-16,y,4,f==3?8:6,!e->direction);
      } else if (guard_pose[j]==4) {
        for (u8 i=0;i<2;++i) {
          u8 slot=base+i;
          bios_sprlist[slot].pos_x=128+x-32+32*(i^(!e->direction));
          bios_sprlist[slot].pos_y=128+y-32;
          bios_sprlist[slot].tile=SENTRY+96+i*16;
          bios_sprlist[slot].width=bios_sprlist[slot].height=3;
          bios_sprlist[slot].h_flip=!e->direction;
          bios_sprlist[slot].v_flip=0;
          bios_sprlist[slot].palette=2;
          bios_sprlist[slot].priority=1;
        }
      } else narrow(base,SENTRY+24*guard_pose[j],x-16,y,4,6,!e->direction);
      base+=2;
    }
  }
  if (talking && !trial && dialog<7) {
    u16 nx=stage_player.x+72;
    narrow(8,!dialog?STATUE:dialog<3?GIRL:SAGE,nx-camera_x-16,floor_at(nx)-camera_y,4,8,0);
  }
  for (u8 i=0;i<3;++i) if (stage_combat.hp>8*i) {
    u8 slot=12+i;
    bios_sprlist[slot].pos_x=128+224+i*8;
    bios_sprlist[slot].pos_y=136;
    bios_sprlist[slot].tile=HEART;
    bios_sprlist[slot].width=bios_sprlist[slot].height=0;
    bios_sprlist[slot].palette=3;
    bios_sprlist[slot].priority=1;
  }
  u8 last=14;
  if (trial && (pan || talking)) {
    narrow(4,STATUE,72,160,4,8,0);
    narrow(6,GIRL,152,160,4,8,1);
    if (camera_y<128) narrow(8,SAGE,112,128-camera_y,4,8,0);
  }
  if (!pan && !talking) stage_items_draw(last,trial,camera_x,-camera_y,256);
  bios_copy_sprlist();
}

static void leave(u8 target,u16 x,u16 y)
{
  bios_vdp_disp_disable();
  vdp_ctrl_16=VDP_REG_WIN_VPOS;
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=0; vdp_data_16=0;
  engine_transition_scene(target,target==FILE_STAGE4A_MMD?FILE_ACT3:target,x,y,&next_module);
}

void main(void)
{
  static const vdp_reg regs[]={VDP_REG_PL_SIZE|VDP_PL_W64|0x10,
    VDP_REG_WIN_ADDR|(BIOS_VDP_DEFAULT_WINDOW>>10),VDP_REG_WIN_HPOS,
    VDP_REG_WIN_VPOS,VDP_REG_MODE4,VDP_REG_MODE3,0};
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  load();
  scroll();
  draw(stage_player.x);
  /* Upload after the long map and font writes. On an intervening VBlank
   * the BIOS can change the VDP destination while display is disabled. */
  bios_load_pal_update((Palette *)road_map);
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=CRAM_W;
  for (u8 i=0;i<64;++i) vdp_data_16=road_map[i+1];
  while ((vdp_hvcounter_v&0xf8)!=0xe0) {}
  bios_vdp_disp_enable();
  for (;;) {
    bios_vblank_wait_default();
    u16 previous=stage_player.x;
    u8 busy=pan || talking;
    if (pan) {
      if (--ascent==4) { pan=0; show(5); }
    } else if (talking) conversation();
    else {
      input();
      if (stage_items_game_over()) return;
      stage_items_tick(trial,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                       !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    }
    scroll();
    draw(previous);
    if (pan || talking || stage_combat.game_over || !stage_player.grounded) continue;
    if (!trial && stage_player.x>=3824) { leave(GATE,120,432); return; }
    if (trial && cleared>=16) {
      if (dialog==6) { leave(FILE_STAGE4A_MMD,32,128); return; }
      bios_vdp_disp_disable();
      pan=1; ascent=1024;
      last_a=999;
      bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB)|VRAM_W,63,63,0);
      bios_dma_xfer_word_ram(to_vdp_addr(STATUE*32),road_sprites+320*32,96*16);
      asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
      scroll();
      bios_vdp_disp_enable();
    }
    if ((bios_joy1_hit&PAD_START) && !busy) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      vdp_ctrl_32=VSRAM_W;
      vdp_data_16=0; vdp_data_16=0;
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
