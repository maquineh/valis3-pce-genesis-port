/* STG5A horizontal rooms. Each column stores 28 words so the VDP can
 * replace one off-screen column per eight pixels of camera travel. */
#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include "phase2_video.h"
#include "phase2_motion.h"
#include <main/io.def.h>
#include <main/memmap.h>
#include <system.h>
#include "phase2_actor.h"

extern u8 next_module,actors[];
extern const u16 gallery1[],gallery3[];
static const u16 *art,*map;
static const u8 *floor_y;
static u16 width,camera_x,last_col,tick,killed;
static u8 walk,zone,final_room,shot_timer;
static s16 shot_x,shot_y,shot_v;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[2];

static void column(u16 x)
{
  if (x>=width/8) return;
  const u16 *cells=map+x*28;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+2*(x&63))|VRAM_W;
  for (u8 y=0;y<28;++y) vdp_data_16=*cells++;
}

static void scroll(void)
{
  camera_x=stage_player.x>120?stage_player.x-120:0;
  if (camera_x>width-256) camera_x=width-256;
  u16 col=camera_x>>3;
  if (last_col!=col) {
    vdp_ctrl_16=VDP_REG_AUTOINC|128;
    if (last_col+1==col) column(col+32);
    else if (last_col==col+1) column(col);
    else for (u16 x=col;x<=col+32;++x) column(x);
    last_col=col;
  }
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=-camera_x;
  vdp_data_16=-(camera_x>>1);
}

static void reset(void)
{
  stage_player=(StagePhysics){32,floor_y[40]-16,0,1};
  stage_combat_init(&stage_combat,enemies,0,0,0,0,0,0,0,0);
  stage_combat.hp=campaign_items.hp;
  zone=255;
  last_col=999;
  shot_v=0;
  walk=jump_extend=0;
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  u16 keys=bios_joy1_hold;
  stage_combat_face(&stage_combat,keys&PAD_LEFT,keys&PAD_RIGHT);
  s16 x=p->x,feet=p->y+16;
  u8 jump=p->grounded && (bios_joy1_hit&PAD_B);
  if (jump && (keys&PAD_DOWN)) stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    --p->slide_timer;
    x+=p->slide_dir?3:-3;
  } else {
    x+=keys&PAD_LEFT?-2:keys&PAD_RIGHT?2:0;
    if (jump) {
      jump_extend=16;
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_JUMP);
    }
  }
  if (x<0) x=0;
  if (x>width-16) x=width-16;
  if (jump_extend && (keys&PAD_B)) { p->vy=-20; --jump_extend; }
  else jump_extend=0;
  if (p->vy<24) p->vy+=2;
  s16 step=p->vy/4,dest=feet+(step?step:1);
  s16 floor=floor_y[x+8];
  if (floor && feet>floor+3 && x!=p->x) {
    x=p->x;
    floor=floor_y[x+8];
  }
  if (floor && step>=0 && feet<=floor+3 && (dest>=floor || p->grounded)) {
    dest=floor; p->grounded=1; p->vy=0;
  } else p->grounded=0;
  if (dest<48) { dest=48; p->vy=0; jump_extend=0; }
  if (dest>232) {
    stage_combat.hp=0;
    stage_combat_set_dead(&stage_combat,1);
  }
  if (x==p->x || !p->grounded) walk=0;
  else if (++walk>48) walk=1;
  p->x=x; p->y=dest-16;
}

static u8 guard(void) { return final_room && zone==3; }

static void encounter(void)
{
  u8 area=stage_player.x/384;
  if (area!=zone) {
    zone=area;
    s16 base=area*384;
    for (u8 i=0;i<2;++i) {
      s16 start=base+160+i*152;
      enemies[i]=(StageEnemy){start,96,start-58,start+54,1,
          !(killed&(1u<<(zone*2+i))),0,0};
    }
    if (guard()) {
      enemies[0].x=1440; enemies[0].y=160; enemies[0].hp=12;
      enemies[1].alive=0;
    }
    shot_v=0;
    shot_timer=50;
  }
  for (u8 i=0;i<2;++i) {
    StageEnemy *e=enemies+i;
    if (!e->alive || e->hit_flash) continue;
    if (guard()) {
      s16 dx=stage_player.x-e->x;
      e->direction=dx>0;
      if (dx>22 || dx< -22) e->x+=e->direction?1:-1;
      if (e->x<1280) e->x=1280;
      if (e->x>1500) e->x=1500;
      if (shot_timer) --shot_timer;
      else if (!shot_v) {
        shot_x=e->x+8; shot_y=e->y-4;
        shot_v=e->direction?3:-3;
        shot_timer=e->hp>6?64:36;
      }
    } else {
      e->x+=e->direction?1:-1;
      if (e->x<=e->left) e->direction=1;
      if (e->x>=e->right) e->direction=0;
      u8 t=(tick+i*64)&127;
      e->y=88+(t<64?t:127-t);
    }
  }
  if (shot_v) {
    shot_x+=shot_v;
    if (!enemies[0].alive || shot_x<1152 || shot_x>=1536) shot_v=0;
    else if (!stage_combat.invulnerable && !stage_player.slide_timer &&
             shot_x>=stage_player.x && shot_x<=stage_player.x+16 &&
             shot_y>=stage_player.y-20 && shot_y<=stage_player.y+16) {
      stage_combat.invulnerable=48;
      stage_combat.hp=stage_combat.hp>4?stage_combat.hp-4:0;
      if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
      shot_v=0;
    }
  }
}

static void draw(void)
{
  scroll();
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk);
  u8 flip=!stage_combat.facing;
  draw_actor(0,352+frame*48,stage_player.x-camera_x-(flip?40:8),stage_player.y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),7);
  u8 last=5;
  if (guard()) {
    StageEnemy *e=enemies;
    s16 x=e->x-camera_x-24;
    draw_actor(4,816+((tick>>3)&1)*64,x,e->y-48,64,64,2,!e->direction,
               e->alive && x<256 && x> -64 && !(e->hit_flash&1),7);
    last=7;
    if (shot_v) last=stage_items_sprite(last,shot_x-camera_x-4,shot_y-4,ITEM_SPARK,256);
    for (u8 i=0;i<e->hp;i+=2)
      last=stage_items_sprite(last,8+i*4,8,ITEM_SPARK,256);
  } else for (u8 i=0;i<2;++i) {
    StageEnemy *e=enemies+i;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[4+i];
    s16 x=e->x-camera_x;
    sat[0]=e->alive && x>=-24 && x<264 ? 120+e->y : 0;
    sat[1]=0x0f00|(i?0:5);
    sat[2]=0x4000|(784+((tick>>2)&1)*16)|(e->direction?0x800:0);
    sat[3]=120+x;
  }
  for (u8 i=0;i<stage_combat.hp;i+=8)
    last=stage_items_sprite(last,220+i,8,ITEM_HEAL,256);
  stage_items_draw(last,0,camera_x,0,256);
  bios_copy_sprlist();
}

void main(void)
{
  static const vdp_reg regs[]={VDP_REG_PL_SIZE|VDP_PL_W64|VDP_PL_H32,
    VDP_REG_MODE4,VDP_REG_MODE3,VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,0};
  final_room=next_module==FILE_PLANETS_MMD;
  art=final_room?gallery3:gallery1;
  width=final_room?1536:3072;
  map=art+65+352*16+64*28;
  floor_y=(const u8 *)(map+(width/8)*28);
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  phase2_scroll(0);
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(art+65),352*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(352*32),actors,592*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)(art+65+352*16),64*28);
  reset();
  tick=killed=0;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    u16 y=floor_y[stage_player.x+8];
    if (y) stage_player.y=y-16;
    else reset();
  }
  stage_items_begin(next_module,&stage_combat.hp);
  stage_items_upload();
  encounter();
  draw();
  phase2_reveal((Palette *)art);
  for (;;) {
    bios_vblank_wait_default();
    ++tick;
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        campaign_lose_life();
        if (stage_items_game_over()) return;
        reset();
        encounter();
      }
      draw();
      continue;
    }
    move();
    encounter();
    u8 attack=(bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                       32,112,0,stage_player.slide_timer!=0);
    if (stage_player.slide_timer)
      stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                               &stage_player.slide_hit,campaign_items.power);
    for (u8 i=0;i<2;++i) if (!enemies[i].alive) killed|=1u<<(zone*2+i);
    stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                     !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    draw();
    if (stage_player.grounded && stage_player.x>=width-32 && !stage_combat.game_over &&
        (!final_room || !enemies[0].alive)) {
      bios_vdp_disp_disable();
      if (final_room) {
        engine_stop_cdda();
        next_module=FILE_GAME_MMD;
      } else engine_transition_scene(FILE_TOWER2_MMD,FILE_TOWER2_MMD,32,2496,&next_module);
      return;
    }
    if ((bios_joy1_hit&PAD_START) && !stage_combat.game_over && stage_player.grounded) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
