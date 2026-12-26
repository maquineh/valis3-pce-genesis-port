#include "shared.h"
#define STAGE_LONG_SLIDE
#define STAGE_ENEMY_MAX 28
#include "stage_physics.h"
#define WATERFALL_ROOM
#include "stage_combat.h"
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

/* Reuse stage1a_init.s to keep the stack below the BIOS palette cache. */
u32 stage1a_saved_stack_pointer;
extern u8 next_module;
extern u8 room_tiles[], room_palette[], room_actors[];
extern u16 room_map[];
StagePhysics stage_player;
/* $C728 starts 31 one-pixel steps opposite the facing direction. */
static u8 recoil_ticks;
#include "stage2_hurt.h"
#include "stage2_vertical.h"
#include "stage2_wall.h"
#include "stage2_motion.h"
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];

#define SCENE_ID FILE_STAGE2A2_MMD
#define PLAYER 64
#define SCORPION (PLAYER+432)
#define WINDOW 0xf000
static u16 camera_y, water;
static u8 section,crest;
static u16 cleared;
#include "coast_scorpion.h"
static u8 walk_tick, defeated, pose;
static void hurt(u8 damage);
static u16 floor_height(u16 x,u16 low,u16 high);
#include "falls_plants.h"
#include "coast_storm.h"
#include "falls_jumpers.h"
extern const u16 falls[];
static u16 first_row;

static u16 falls_support(u16 x,u16 low,u16 high,u8 player)
{
  if (crest) return low<=192 && high>=192 && x>=64 ? 192 : 0;
  const u8 *grid=(const u8 *)(falls+10240);
  for (u16 y=low>>3;y<=high>>3 && y<320;++y) {
    const u8 *cell=grid+(y<<5)+(x>>3);
    u8 v=*cell;
    /* STG2A flat ledges catch the foot at x0-4 through x1+5.
     * The ascending ramp takes precedence over its adjoining flat. */
    if (player && !v && !(y==244 && x>=96)) {
      if ((x&7)>=4 && x<248 && cell[1]==1) v=1;
      if ((x&7)<5 && x>=8 && cell[-1]==1) v=1;
    }
    if (v) {
      u16 h=y*8+v-1;
      /* The three ramps store the height at the centre of each 8px
       * column. Interpolate at the player's foot instead of stepping. */
      if (v==3 || v==7) {
        s16 offset=(s16)((x&7)>>1)-2;
        h+=h>=1888 && h<1952 ? -offset-player : offset;
      }
      if (h>=low && h<=high) return h;
    }
  }
  return 0;
}

static u16 floor_height(u16 x,u16 low,u16 high)
{
  return falls_support(x,low,high,0);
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

/* STG2A $A03C..$A074, $53F1. The signed high byte changes
 * at +48 and -32.5 px. All three lifts move in phase. */
static const s16 lift_x[]={48,128,192},lift_base[]={1552,1280,1008};
static s16 lift_half,lift_dir;
static u8 riding;

static void lifts_step(void)
{
  s16 old=lift_half>>1;
  lift_half+=lift_dir;
  if (lift_half==96 || lift_half==-65) lift_dir=-lift_dir;
  if (riding && stage_player.grounded)
    stage_player.y+=(lift_half>>1)-old;
}

/* $5259 checks horizontal distance <30 and allows less than
 * four pixels above or eight below the moving surface. */
static u16 lift_contact(s16 center,s16 feet)
{
  for (u8 i=0;i<3;++i) {
    s16 dx=center-lift_x[i],dy=2*(feet-lift_base[i])-lift_half;
    if (dx>-30 && dx<30 && dy>-8 && dy<16) {
      riding=i+1;
      return lift_base[i]+(lift_half>>1);
    }
  }
  return 0;
}

static u8 lifts_draw(u8 last)
{
  /* Use the waterfall stone tiles already resident in VRAM. */
  for (u8 i=0;i<3;++i) {
    s16 y=lift_base[i]+(lift_half>>1)-camera_y;
    if (y<=-16 || y>=224 || last>57) continue;
    for (u8 j=0;j<6;++j) {
      bios_sprlist[last].next=last+1;
      volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
      sat[0]=128+y;
      sat[1]=0x0100;
      sat[2]=j==0?1197:j==5?1199:1193;
      sat[3]=128+lift_x[i]-24+j*8;
    }
  }
  bios_sprlist[last].next=0;
  return last;
}

static void restart(void)
{
  motion_reset();
  recoil_ticks=0;
  sword_reset();
  crest=0;
  lift_half=riding=0;
  lift_dir=1;
  stage_player = (StagePhysics){80,172,0,1};
  camera_y = 2308;
  first_row=999;
  stage_combat_init(&stage_combat, stage_enemies,64,296,48,74,194,184,170,202);
  plants_reset(1);
  storm_reset();
  jumpers_reset();
  section=255;
  cleared=0;
  scorpion_reset(0);
  defeated = walk_tick = pose = jump_extend = 0;
}

static void summit(u16 x)
{
  motion_reset();
  recoil_ticks=0;
  sword_reset();
  crest=1;
  camera_y=32;
  first_row=999;
  stage_player=(StagePhysics){x,144,0,1};
  scorpion_reset(0);
  walk_tick=jump_extend=pose=0;
  plants_reset(0);
  storm_reset();
  jumpers_reset();
  stage_enemies[0].alive=stage_enemies[1].alive=0;
}

static void move_player(s16 recoil)
{
  StagePhysics *p = &stage_player;
  s16 x = p->x, feet = p->y+camera_y+16;
  u8 jump = !recoil && (bios_joy1_hit & PAD_B) && p->grounded;
  if (jump && (bios_joy1_hold & PAD_DOWN) && !p->slide_timer)
    stage_slide_start(p,stage_combat.facing);
  u16 forced=recoil || p->slide_timer;
  if (forced) motion_reset();
  u16 blocked=0;
  s16 start=x=crest?x:motion_contact(x,feet,&blocked);
  if (recoil) { x+=recoil; jump_extend=0; }
  else if (p->slide_timer) {
    x += p->slide_dir ? 3 : -3;
    --p->slide_timer;
  } else {
    s16 dir=!!(bios_joy1_hold&PAD_RIGHT)-!!(bios_joy1_hold&PAD_LEFT);
    x+=crest?2*dir:motion_step(dir,blocked);
    if (jump) {
      p->vy=-20;
      jump_extend=jump_duration(!!(bios_joy1_hold&PAD_UP),dir!=0);
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_JUMP);
    }
  }
  if (crest) {
    if (x<56) x=56;
    if (x>240) x=240;
  } else {
    if (x<8) x=8;
    if (x>232) x=232;
    if (forced) x=motion_wall(start,x,feet);
  }
  s16 step=stage2_vertical(p,&jump_extend,!!(bios_joy1_hold&PAD_B),recoil);
  s16 next=feet+step;
  u16 h=0;
  if (p->grounded && step==0) h=falls_support(x+8,feet-5,feet+5,1);
  else if (!recoil) {
    if (p->vy>0) h=falls_support(x+8,feet-source_descent(p->vy),feet,1);
  } else if (step>=0)
    h=falls_support(x+8,feet-(p->grounded?5:0),feet+(p->grounded?5:next-feet),1);
  riding=0;
  if (!crest && p->vy>=0) {
    u16 lift=lift_contact(x+8,feet);
    if (lift) h=lift;
  }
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

static void hurt(u8 damage)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.invulnerable=ASCENT_HURT;
  stage_combat.hp = stage_combat.hp>damage ? stage_combat.hp-damage : 0;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}


static void enemies(void)
{
  if (crest) return;
  StageEnemy *bug=stage_enemies+1;
  plants_step(0,camera_y);
  storm_step();
  jumpers_step();
  s16 px=stage_player.x;
  static const u16 land[][6]={
    /* Records 39,34,30. Waterfall local Y starts at world row 512. */
    {48,336,0,0,0,0},{176,736,216,736,287,432},
    {128,1360,136,1520,223,288},{72,1632,0,0,0,0},
    {176,2256,200,2208,351,416}
  };
  u8 band=(camera_y+112)>>9;
  const u16 *loc=land[band];
  if (section!=band) {
    section=band;
    defeated=cleared>>(band*3);
    pose=0;
    scorpion_reset(loc[2]-8);
    *bug=(StageEnemy){loc[2]-8,0,0,240,12,loc[2] && !(defeated&2),0,0};
  }
  s16 by=loc[3]-16;
  bug->y=by-camera_y;
  if (bug->alive && !bug->hit_flash && bug->y>=24 && bug->y<232) {
    pose=scorpion_step(bug,px,stage_player.y,loc[4]-16,loc[5]-16);
  }
}

static void display(void)
{
  StageEnemy *bug=stage_enemies+1;
  static const u16 offsets[]={0,48,96,144,192,240,304};
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk_tick);
  u8 flip=!stage_combat.facing;
  if (recoil_ticks>1)
    hurt_draw(stage_player.x+8,stage_player.y+16,flip,recoil_ticks);
  else draw_actor(0,PLAYER+frame*48,stage_player.x-(flip?40:8),stage_player.y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),8);
  u8 action=bug->hit_flash ? 0 : pose;
  u8 w=action>=5?64:48;
  s16 origin=action==6?16:24;
  s16 x=bug->x+8-(bug->direction?origin:w-origin);
  if (action==6) x+=bug->direction?8:-8;
  draw_actor(4,bug->hit_flash?896:SCORPION+offsets[action],x,bug->y-48,w,64,2,
             !bug->direction,bug->alive && bug->y>=24 && bug->y<272,8);
  u8 last=jumpers_draw(storm_draw(plants_draw(7,0,0),0,0));
  for (u8 i=4;i<=last;++i) bios_sprlist[i].priority=0;
  if (!crest) last=lifts_draw(last);
  stage_items_draw(last,0,0,-camera_y,256);
  bios_copy_sprlist();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  stream();
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y;
  vdp_data_16=((camera_y>>1)-water)&511;
  ascent_hud(WINDOW,room_map,stage_combat.hp);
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
  bios_dma_xfer_word_ram(to_vdp_addr(1280*32),room_actors+960*32,40*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1320*32),room_actors+800*32,32*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1352*32),room_actors+1000*32,48*16);
  hurt_load();
  bios_dma_xfer_word_ram(to_vdp_addr(1440*32),(u8 *)(falls_storm+8),16*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1088*32),(u8 *)(falls+15360),192*16);
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)(room_map+2208),2048);
  restart();
  water=0;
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
  /* Reveal the first ledge with input active from the first lit frame. */
  const u16 *colors=(const u16 *)(room_palette+2);
  u8 level=1;
#ifdef VALIS3_PAL
  u8 water_phase=0;
#endif
  for (;;) {
    bios_vblank_wait_default();
    if (level<7) {
      ++level;
      vdp_ctrl_16=VDP_REG_AUTOINC|2;
      vdp_ctrl_32=CRAM_W;
      for (u8 i=0;i<64;++i) {
        u16 c=colors[i],r=(c>>1)&7,g=(c>>5)&7,b=(c>>9)&7;
        vdp_data_16=((r>level?level:r)<<1)|((g>level?level:g)<<5)|((b>level?level:b)<<9);
      }
      if (level==2) {
        bios_vdp_disp_enable();
        continue; /* Present the spawn pose before the first input poll. */
      }
      if (level==7) bios_load_pal_update((Palette *)room_palette);
    }

    water+=2;
#ifdef VALIS3_PAL
    /* 120 pixels per second on both video standards. */
    water_phase+=2;
    if (water_phase>=5) { water_phase-=5; ++water; }
#endif
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        stage_items_lose_life();
        if (stage_items_game_over()) return;
        restart();
        stage_combat.hp=campaign_items.hp;
        stage_combat.invulnerable=ASCENT_HURT;
      }
      display();
      continue;
    }
    u8 old=stage_combat.hp;
    s16 recoil=recoil_ticks?(stage_combat.facing?-1:1):0;
    if (recoil_ticks) --recoil_ticks;
    else stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
    if (!crest) lifts_step();
    move_player(recoil);
    enemies();
    u8 attack=!recoil && (bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    u8 hit=stage_items_attack(&stage_combat,stage_enemies,attack,
      stage_player.x,stage_player.y,80,172,0,stage_player.slide_timer!=0,0,camera_y);
    if (stage_player.slide_timer && stage_combat_slide_power(&stage_combat,stage_enemies,
        stage_player.x,stage_player.y,&stage_player.slide_hit,campaign_items.power)) hit=1;
    if (!stage_enemies[1].alive) defeated|=2;
    cleared|=(u16)(defeated&7)<<(section*3);
    if (old>stage_combat.hp && stage_combat.hp) {
      recoil_ticks=31;
      stage_combat.invulnerable=ASCENT_HURT;
      stage_combat.attack_flash=0;
    }
    if (sword_fired) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_SWORD);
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
