#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
#define WATERFALL_ROOM
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include "phase2_video.h"
#include "phase2_motion.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include <system.h>
#include <types.h>
#include "phase2_actor.h"

extern u8 next_module;
extern u8 room_tiles[], room_palette[], room_actors[];
extern u16 room_map[];
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];

#define SCENE_ID FILE_STAGE2A2_MMD
#define PLAYER 64
#define SCORPION (PLAYER+432)
#define WINDOW 0xf000
static u16 camera_y, water, clock_tick;
static u8 flying,section,crest;
static u16 cleared;
static u8 walk_tick, shown_hp, defeated, attack_tick, pose;
static s16 dart_x, dart_y, dart_v;
extern const u16 falls[];
static u16 first_row;

static u16 floor_height(u16 x,u16 low,u16 high)
{
  if (crest) return low<=192 && high>=192 && x>=64 ? 192 : 0;
  const u8 *grid=(const u8 *)(falls+10240);
  for (u16 y=low>>3;y<=high>>3 && y<320;++y) {
    u8 v=grid[(y<<5)+(x>>3)];
    if (v) {
      u16 h=y*8+v-1;
      if (h>=low && h<=high) return h;
    }
  }
  return 0;
}

static void stream_row(u16 y)
{
  if (y>=320) return;
  const u16 *src=falls+(crest?18432:0)+(y<<5);
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+((y&63)<<6))|VRAM_W;
  for (u8 x=0;x<32;++x) vdp_data_16=*src++;
}

static void stream(void)
{
  u16 top=camera_y>>3;
  if (top==first_row) return;
  if (top+1==first_row) stream_row(top);
  else if (top==first_row+1) stream_row(top+28);
  else for (u16 y=top;y<=top+28;++y) stream_row(y);
  first_row=top;
}

static void restart(void)
{
  crest=0;
  stage_player = (StagePhysics){80,172,0,1};
  camera_y = 2308;
  first_row=999;
  stage_combat_init(&stage_combat, stage_enemies,64,296,48,74,194,184,170,202);
  flying = 0;
  section=255;
  cleared=0;
  defeated = walk_tick = attack_tick = pose = jump_extend = 0;
  dart_v = 0;
  shown_hp = 255;
}

static void summit(u16 x)
{
  crest=1;
  camera_y=32;
  first_row=999;
  stage_player=(StagePhysics){x,144,0,1};
  walk_tick=jump_extend=attack_tick=pose=0;
  dart_v=0;
  stage_enemies[0].alive=stage_enemies[1].alive=0;
}

static void move_player(void)
{
  StagePhysics *p = &stage_player;
  s16 x = p->x, feet = p->y+camera_y+16;
  u8 jump = (bios_joy1_hit & PAD_B) && p->grounded;
  if (jump && (bios_joy1_hold & PAD_DOWN) && !p->slide_timer)
    stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    x += p->slide_dir ? 3 : -3;
    --p->slide_timer;
  } else {
    if (bios_joy1_hold & PAD_RIGHT) x+=2;
    if (bios_joy1_hold & PAD_LEFT) x-=2;
    if (jump) {
      p->vy=-20;
      jump_extend=34;
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_JUMP);
    }
  }
  if (x<0) x=0;
  if (crest && x<56) x=56;
  if (x>240) x=240;
  if (jump_extend && (bios_joy1_hold & PAD_B)) {
    --jump_extend;
    p->vy=-20;
  } else jump_extend=0;
  if (p->vy<24) p->vy+=2;
  s16 step = p->vy/4;
  s16 next = feet + (step ? step : 1);
  u16 h=step>=0?floor_height(x+8,feet-(p->grounded?5:0),feet+(p->grounded?5:next-feet)):0;
  p->grounded=h!=0;
  if (h) { next=h; p->vy=0; }
  if (next<88) { next=88; p->vy=0; jump_extend=0; }
  if (next>=2544) { stage_combat.hp=0; stage_combat_set_dead(&stage_combat,1); }
  if (next<camera_y+132) camera_y=next>132 ? next-132 : 0;
  if (next>camera_y+188) camera_y=next-188;
  if (camera_y>2336) camera_y=2336;
  if (crest) camera_y=32;
  if (x==p->x || !p->grounded) walk_tick=0;
  else if (++walk_tick>48) walk_tick=1;
  p->x=x; p->y=next-camera_y-16;
}

static void hurt(void)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.invulnerable=60;
  stage_combat.hp = stage_combat.hp>8 ? stage_combat.hp-8 : 0;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}


static void enemies(void)
{
  if (crest) return;
  StageEnemy *plant=stage_enemies, *bug=plant+1;
  s16 px=stage_player.x, py=stage_player.y+camera_y;
  static const u16 land[][4]={
    {48,336,176,176},{176,736,64,864},{128,1360,192,1216},
    {72,1632,176,1824},{176,2256,64,2336}
  };
  u8 band=camera_y>>9;
  const u16 *loc=land[band];
  if (section!=band) {
    section=band;
    defeated=cleared>>(band*3);
    flying=255;
    pose=attack_tick=0;
    *bug=(StageEnemy){loc[2]-8,0,0,240,3,!(defeated&2),0,0};
  }
  u8 upper = !band && camera_y<180;
  if (upper!=flying) {
    flying=upper;
    *plant=(StageEnemy){upper?24:loc[0]-8,0,0,240,2,1,1,0};
    dart_v=0;
  }
  plant->alive=!(defeated & (upper?4:1));
  if (upper) {
    if (!plant->hit_flash && plant->alive) {
      if ((clock_tick&63)==0) plant->direction=px>plant->x;
      plant->x+=plant->direction?2:-2;
      if (plant->x<8) { plant->x=8; plant->direction=1; }
      if (plant->x>232) { plant->x=232; plant->direction=0; }
    }
    u8 t=clock_tick&63;
    plant->y=130+(t<32?t:63-t)*2-camera_y;
  } else {
    plant->y=loc[1]-16-camera_y;
    if (plant->alive && !plant->hit_flash && !dart_v &&
        (clock_tick%96)==72 && plant->y>48 && plant->y<220) {
      dart_x=plant->x+8; dart_y=loc[1]-20; dart_v=px<plant->x?-3:3;
    }
  }
  s16 by=loc[3]-16;
  bug->y=by-camera_y;
  if (bug->alive && !bug->hit_flash && bug->y>=24 && bug->y<232) {
    s16 dx=px-bug->x;
    if (!attack_tick) {
      bug->direction=dx>0;
      if (dx>=-46 && dx<=46 && py>by-36 && py<by+24) attack_tick=1;
      else {
        bug->x+=bug->direction?1:-1;
        if (bug->x<loc[2]-28) bug->x=loc[2]-28;
        if (bug->x>loc[2]+12) bug->x=loc[2]+12;
        pose=(clock_tick>>3)&3;
      }
    }
    if (attack_tick) {
      u8 t=attack_tick++;
      pose=t<7?4:t<10?5:t<20?6:t<24?5:t<30?4:0;
      if (t==42) attack_tick=0;
      if (pose==6 && py>by-36 && py<by+12 && (bug->direction?dx:-dx)>=0 && (bug->direction?dx:-dx)<=47)
        hurt();
    }
  }
  if (dart_v) {
    dart_x+=dart_v;
    if (dart_x<0 || dart_x>255) dart_v=0;
    else if (dart_x>=px && dart_x<=px+16 && dart_y>=py-24 && dart_y<=py+16) {
      hurt(); dart_v=0;
    }
  }
}

static void display(void)
{
  StageEnemy *bug=stage_enemies+1, *plant=stage_enemies;
  static const u16 offsets[]={0,48,96,144,192,240,304};
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk_tick);
  u8 flip=!stage_combat.facing;
  draw_actor(0,PLAYER+frame*48,stage_player.x-(flip?40:8),stage_player.y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),8);
  u8 action=bug->hit_flash ? 0 : pose;
  u8 w=action>=5?64:48;
  s16 origin=action==6?16:24;
  s16 x=bug->x+8-(bug->direction?origin:w-origin);
  draw_actor(4,bug->hit_flash?896:SCORPION+offsets[action],x,bug->y-48,w,64,2,
             !bug->direction,bug->alive && bug->y>=24 && bug->y<272,8);
  for (u8 i=4;i<8;++i) bios_sprlist[i].priority=0;
  volatile u16 *sat=(volatile u16 *)&bios_sprlist[8];
  sat[0]=plant->alive && plant->y>24 && plant->y<232 ? 128+plant->y-8 : 0;
  sat[1]=0x0f00;
  sat[2]=0x4000 | (plant->hit_flash ? 944 :
      1024+(flying?32:0)+((clock_tick>>(flying?2:4))&1)*16);
  if (flying && plant->direction) sat[2]|=0x0800;
  sat[3]=120+plant->x;
  u8 last=8;
  if (dart_v && dart_y>=camera_y+44)
    last=stage_items_sprite(last,dart_x-4,dart_y-camera_y-4,ITEM_SPARK,256);
  stage_items_draw(last,0,0,-camera_y,256);
  bios_copy_sprlist();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  stream();
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y;
  vdp_data_16=((camera_y>>1)-water)&511;
  if (shown_hp!=stage_combat.hp) {
    vdp_ctrl_32=to_vdp_addr(WINDOW)|VRAM_W;
    for (u16 i=0;i<160;++i) {
      u16 tile=room_map[i];
      if (i>=36 && i<48 && (i-36)*2>=stage_combat.hp) tile=room_map[0];
      vdp_data_16=tile|0x8000;
    }
    shown_hp=stage_combat.hp;
  }
}

void main(void)
{
  static const vdp_reg regs[]={
    VDP_REG_PL_SIZE|VDP_PL_W32|0x10, /* 32x64 cells */
    VDP_REG_MODE4,VDP_REG_MODE3,VDP_REG_WIN_ADDR|(WINDOW>>10),
    VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS|5,0};
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  phase2_scroll(0);
  bios_dma_xfer_word_ram(to_vdp_addr(0),room_tiles,61*16);
  bios_dma_xfer_word_ram(to_vdp_addr(PLAYER*32),room_actors,896*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1024*32),room_actors+896*32,64*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1088*32),(u8 *)(falls+15360),192*16);
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)(room_map+2208),2048);
  restart();
  clock_tick=water=0;
  u16 sx=80,sy=172;
  if (engine_resume_position(SCENE_ID,&sx,&sy)) {
    /* New checkpoints use 160px vertical bands. Reserve band zero for old saves. */
    if ((sx>>8)==17 && (sx&255)>=56 && (sx&255)<=240) summit(sx&255);
    else if (sx>=256 && (sx&255)<=240 && sy<160) {
      u16 world=((sx>>8)-1)*160+sy;
      if (world>=72 && world<=2480) {
        stage_player.x=sx&255;
        camera_y=world>116?world-116:0;
        if (camera_y>2336) camera_y=2336;
        stage_player.y=world-camera_y;
        stage_player.grounded=0;
      }
    } else if (sx<=208 && sy<=172) stage_player.x=sx;
  }
  stage_items_begin(SCENE_ID,&stage_combat.hp);
  stage_items_upload();
  enemies();
  display();
  engine_repeat_cdda(24);
  phase2_reveal((Palette *)room_palette);
  for (;;) {
    bios_vblank_wait_default();
    ++clock_tick;
    water+=2;
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        campaign_lose_life();
        if (stage_items_game_over()) return;
        restart();
        stage_combat.hp=campaign_items.hp;
        stage_combat.invulnerable=60;
      }
      display();
      continue;
    }
    u8 old=stage_combat.hp;
    stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
    move_player();
    enemies();
    u8 attack=(bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    u8 hit=stage_items_attack(&stage_combat,stage_enemies,attack,
      stage_player.x,stage_player.y,80,172,0,stage_player.slide_timer!=0);
    if (stage_player.slide_timer && stage_combat_slide_power(&stage_combat,stage_enemies,
        stage_player.x,stage_player.y,&stage_player.slide_hit,campaign_items.power)) hit=1;
    if (!stage_enemies[0].alive) defeated|=flying?4:1;
    if (!stage_enemies[1].alive) defeated|=2;
    cleared|=(u16)(defeated&7)<<(section*3);
    if (attack) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_SWORD);
    if (hit || old>stage_combat.hp)
      engine_audio_command(CMD_PLAY_SFX,old>stage_combat.hp?CITY_SFX_HURT:CITY_SFX_HIT);
    stage_items_tick(0,stage_player.x+8,stage_player.y+camera_y+16,&stage_combat.hp,
        !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash && !stage_spell_input());
    display();
    if (!crest && stage_player.grounded && stage_player.y+camera_y==160 &&
        stage_player.x>=216 && !stage_combat.game_over) {
      bios_vdp_disp_disable();
      summit(80);
      display();
      phase2_reveal((Palette *)room_palette);
      continue;
    }
    if (crest && stage_player.grounded && stage_player.x>=232 &&
        !stage_combat.game_over) {
      bios_vdp_disp_disable();
      engine_transition_scene(FILE_STAGE2B_MMD,FILE_STAGE2B_MMD,32,128,&next_module);
      return;
    }
    if ((bios_joy1_hit&PAD_START) && !stage_combat.game_over) {
      u16 world=stage_player.y+camera_y;
      if (crest) engine_save_position(SCENE_ID,stage_player.x+(17<<8),144);
      else engine_save_position(SCENE_ID,stage_player.x+((1+world/160)<<8),world%160);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
