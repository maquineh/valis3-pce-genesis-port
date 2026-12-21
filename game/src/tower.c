#include "shared.h"
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 3
#define GALLERY_ROOM
#include "stage_combat.h"
#define TOWER_ROOM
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

extern u8 next_module, tower_actors[];
extern const u16 tower1_data[], tower2_data[];
static const u16 *tower_data;
#define REAR (tower_data+65+176*16)
#define FRONT (REAR+2048)
#define FLOORS (FRONT+10240)
#define TRAPS (FLOORS+160)
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[STAGE_ENEMY_MAX];
static u16 camera_y, tick, last_row;
static u8 walk;
#define KNIGHT_TILE 640
#define KNIGHT_COUNT 3
#define knight_camera_x 0
#define knight_camera_y ((s16)camera_y)
static u8 knight_floor(s16 x,s16 y)
{
  return x>=0 && x<256 && (FLOORS[y>>4]&(1u<<(x>>4)));
}
#include "stg5_knights.h"

static void stream(void)
{
  /* Keep a 64-row ring around the camera. The back plane wraps independently. */
  u16 row=camera_y>>3;
  if (row!=last_row) {
    u16 begin=row, end=row+29;
    if (last_row+1==row) begin=end-1;
    else if (row+1==last_row) end=begin+1;
    if (end>320) end=320;
    for (u16 i=begin;i<end;++i) {
      vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+64*(i&63))|VRAM_W;
      for (u16 x=0;x<32;++x) vdp_data_16=FRONT[i*32+x];
    }
    last_row=row;
  }
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y&511;
  vdp_data_16=(camera_y>>1)&511;
}

static void reset(void)
{
  stage_player=(StagePhysics){32,2496,0,1};
  stage_combat_init(&stage_combat,enemies,0,0,0,240,0,0,0,240);
  stage_combat.hp=campaign_items.hp;
  camera_y=2336;
  last_row=999;
  const u16 *records=TRAPS+160;
  knight_seed=0x7a16;
  for (u8 i=0;i<KNIGHT_COUNT;++i) {
    if (i>=records[0]) { enemies[i].alive=0; continue; }
    s16 x=records[1+2*i],feet=records[2+2*i];
    enemies[i]=(StageEnemy){x-8,feet-16,x*2,x,20,1,0,0};
    knight_frame[i]=41;
    knight_recovery[i]=0;
    knight_age[i]=knight_block[i]=0;
  }
  walk=jump_extend=0;
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  u16 keys=bios_joy1_hold;
  stage_combat_face(&stage_combat,keys&PAD_LEFT,keys&PAD_RIGHT);
  s16 x=p->x;
  u8 jump=p->grounded && (bios_joy1_hit&PAD_B);
  if (jump && (keys&PAD_DOWN)) stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    --p->slide_timer;
    x+=p->slide_dir?3:-3;
  } else {
    x+=keys&PAD_LEFT?-2:keys&PAD_RIGHT?2:0;
    if (jump) {
      jump_extend=21;
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_JUMP);
    }
  }
  if (x<0) x=0;
  if (x>240) x=240;
  if (jump_extend && (keys&PAD_B)) { p->vy=-20; --jump_extend; }
  else jump_extend=0;
  if (p->vy<24) p->vy+=2;
  s16 step=p->vy/4, feet=p->y+16, dest=feet+(step?step:1);
  u16 bit=1u<<((x+8)>>4);
  p->grounded=0;
  if (dest>=feet) {
    u16 row=(feet+15)>>4;
    if (row<160 && dest>=row*16) {
      if ((TRAPS[row]&bit) && !stage_combat.invulnerable) {
        stage_combat.hp=stage_combat.hp>8?stage_combat.hp-8:0;
        stage_combat.invulnerable=60;
        p->vy=-18;
        if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
      } else if (FLOORS[row]&bit) {
        dest=row*16; p->vy=0; p->grounded=1;
      }
    }
  }
  if (dest<64) { dest=64; jump_extend=0; p->vy=0; }
  if (dest>2512) dest=2512;
  if (x==p->x || !p->grounded) walk=0;
  else if (++walk>48) walk=1;
  p->x=x; p->y=dest-16;
  if (dest<camera_y+110) camera_y=dest>110?dest-110:0;
  if (dest>camera_y+176) camera_y=dest-176;
}

static void draw(void)
{
  stream();
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk);
  u8 flip=!stage_combat.facing;
  draw_actor(0,176+frame*48,stage_player.x-(flip?40:8),stage_player.y-camera_y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),5);
  u8 last=draw_knights();
  for (u8 i=0;i<stage_combat.hp;i+=8)
    last=stage_items_sprite(last,220+i,8,ITEM_HEAL,256);
  stage_items_draw(last,0,0,-camera_y,256);
  bios_copy_sprlist();
}

void main(void)
{
  static const vdp_reg regs[]={VDP_REG_PL_SIZE|VDP_PL_W32|0x10,
    VDP_REG_MODE4,VDP_REG_MODE3,VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,0};
  tower_data=next_module==FILE_TOWER2_MMD?tower2_data:tower1_data;
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  phase2_scroll(0);
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(tower_data+65),176*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(176*32),tower_actors,464*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(KNIGHT_TILE*32),(u8 *)(tower1_data+30978/2+5),292*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)REAR,2048);
  reset();
  tick=0;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    camera_y=stage_player.y>144?stage_player.y-144:0;
    if (camera_y>2336) camera_y=2336;
    stage_player.grounded=0;
  }
  stage_items_begin(next_module,&stage_combat.hp);
  stage_items_upload();
  knights();
  draw();
  phase2_reveal((Palette *)tower_data);
  for (;;) {
    bios_vblank_wait_default();
    ++tick;
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        campaign_lose_life();
        if (stage_items_game_over()) return;
        reset();
        knights();
      }
      draw();
      continue;
    }
    move();
    knights();
    u8 attack=(bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                       32,2496,0,stage_player.slide_timer!=0);
    if (stage_player.slide_timer)
      stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                               &stage_player.slide_hit,campaign_items.power);
    stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                     !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    draw();
    if (stage_player.grounded && stage_player.y==96 && !stage_combat.game_over) {
      u8 target=next_module==FILE_TOWER2_MMD?FILE_PLANETS_MMD:FILE_STAGE5A_MMD;
      engine_transition_scene(target,target,32,target==FILE_PLANETS_MMD?144:112,&next_module);
      return;
    }
    if ((bios_joy1_hit&PAD_START) && !stage_combat.game_over && stage_player.grounded) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
