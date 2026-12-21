/* STG3A: two ice castle corridors and the flooded gate. */
#include "shared.h"
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 8
#include "stage_combat.h"
#define CASTLE_WORLD
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include <system.h>
#include <types.h>
#include "phase2_actor.h"

extern u8 next_module;
extern const u16 castle_room[];
extern u8 castle_sprites[];
static u16 width,room,camera_x,last_a,last_b;
static const u16 *front,*rear;
static const u8 *heights;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[8];
static u8 jump_hold;
#include "castle_lifts.h"
#include "streamed_corridor.h"

enum { HERO=384, GUARD=576, ARCHER=728, ARROW=824, WING=832, HEART=922 };
enum { KNIGHT, BOW, FLY, LEAPER };
static u8 kind[8],age[8],pose[8],strike[8];
static s16 shot_x,shot_y,shot_dx,shot_dy,shot_fraction;
static u8 arrow_pose;
/* Vertical offsets measured at $25B4:$259B over one $90E6 cycle. */
static const s8 flight[128]={
  0,1,3,4,6,8,9,11,12,13,15,16,18,19,20,21,
  22,23,24,25,26,27,28,29,29,30,30,31,31,31,32,32,
  32,32,32,31,31,31,30,30,29,28,28,27,26,25,24,23,
  22,21,19,18,17,16,14,13,11,10,8,7,5,4,2,1,
  0,-2,-3,-5,-6,-8,-10,-11,-12,-14,-15,-17,-18,-19,-21,-22,
  -23,-24,-25,-26,-27,-28,-28,-29,-30,-30,-31,-31,-32,-32,-32,-32,
  -32,-32,-32,-32,-31,-31,-31,-30,-30,-29,-28,-27,-26,-25,-24,-23,
  -22,-21,-20,-19,-17,-16,-15,-13,-12,-10,-9,-7,-6,-4,-3,-1,
};

static void piece(u8 slot,u16 tile,s16 x,s16 y,u8 w,u8 h,u8 flip);
#include "castle_gate.h"

/* Spawn records are sorted by the original world X. Keep one bit per
 * source record so scrolling back never resurrects a defeated actor. */
static const u16 *records;
static u32 cleared,loaded;
static u8 source_id[8],clock16;
static s16 rise[8];

static void spawn(void)
{
  if (room==2) return;
  s16 player=stage_player.x+8;
  for (u8 i=0;i<8;++i) {
    if (source_id[i]==255) continue;
    u8 id=source_id[i];
    s16 dx=(s16)records[1+2*id]-player;
    if (enemies[i].alive && dx>=-184 && dx<=184) continue;
    if (!enemies[i].alive) cleared|=1UL<<id;
    loaded&=~(1UL<<id);
    enemies[i].alive=0;
    source_id[i]=255;
  }
  for (u8 id=0;id<records[0];++id) {
    s16 x=records[1+id*2];
    if (x>player+160) break;
    if (x<player-160 || ((loaded|cleared)&(1UL<<id))) continue;
    u8 slot=0;
    while (slot<8 && source_id[slot]!=255) ++slot;
    if (slot==8) break;
    u16 entry=records[2+id*2];
    u8 type=entry&255;
    u16 feet=entry>>8;
    enemies[slot]=(StageEnemy){x-8,feet-16,x-64,x+48,2,1,x<player,0};
    source_id[slot]=id;
    kind[slot]=type==1?LEAPER:type-2;
    rise[slot]=0;
    age[slot]=strike[slot]=0;
    pose[slot]=type==1?6:0;
    loaded|=1UL<<id;
    stage_player.slide_hit&=~(1u<<slot);
  }
}

static void leap(u8 i,s16 dx)
{
  StageEnemy *e=&enemies[i];
  s16 ground=(records[2+source_id[i]*2]>>8)-16;
  if (!strike[i]) {
    pose[i]=6+(age[i]/6);
    if (++age[i]>=12) age[i]=0;
    if (dx<0) dx=-dx;
    if (clock16 || dx<16 || dx>=48) return;
    strike[i]=1;
    rise[i]=0;
  }
  /* $8EB5, measured via the $584D dispatcher. Signed 12.4 offsets.
   * The first falling step reaches 32 before the 30-unit clamp. */
  u8 t=strike[i]-1;
  if (t) rise[i]+=t>24?30:-112+6*t;
  e->y=ground+(rise[i]>>4);
  pose[i]=t<7?0:t<15?1:t<29?2:t<37?3:t<44?4:5;
  if (++strike[i]>55) {
    strike[i]=age[i]=0;
    e->y=ground;
  }
}

static void reset(void)
{
  u16 start=room==2?40:120;
  stage_player=(StagePhysics){start,support(start+8)-16,0,1,0,0,0};
  stage_combat_init(&stage_combat,enemies,0,0,0,0,0,0,0,0);
  stage_combat.hp=campaign_items.hp;
  last_a=last_b=999;
  shot_dx=jump_hold=0;
  bell_phase=bell_damage=bell_delay=bell_pose=reinforce=0;
  vdp_ctrl_16=VDP_REG_WIN_VPOS;
  lifts_reset();
  loaded=clock16=0;
  for (u8 i=0;i<8;++i) {
    source_id[i]=255;
    enemies[i].alive=enemies[i].hit_flash=0;
  }
  spawn();
}

static void load_room(void)
{
  width=castle_room[0];
  room=castle_room[2];
  front=castle_room+68+384*16;
  rear=front+28*(width/8);
  heights=(const u8 *)(rear+28*(width/16+16));
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(castle_room+68),384*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(HERO*32),castle_sprites,539*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(LIFT_TILE*32),heights+width/8,12*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  if (room==2) gate_load();
  else {
    const u8 *water=heights+width/8+384+(room?32:16);
    records=(const u16 *)(water+300*32);
    bios_dma_xfer_word_ram(to_vdp_addr(976*32),water,300*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  }
  cleared=0;
  reset();
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16 || !support(stage_player.x+8)) reset();
    else {
      stage_player.y=support(stage_player.x+8)-16;
      spawn();
    }
  }
  stage_items_begin(FILE_STAGE3A_MMD,&stage_combat.hp);
  corridor_shift=3*room;
  for (u8 i=0;i<3;++i) {
    u16 x=(i+1)*(width/4);
    while (x<width-16 && !support(x)) x+=8;
    corridor_pickups[i]=(StagePickup){x,support(x)-8,i==1?ITEM_POWER:ITEM_RECOVER,0,0};
  }
  stage_items_upload();
}

static void hit(u8 damage)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.hp=stage_combat.hp>damage?stage_combat.hp-damage:0;
  stage_combat.invulnerable=72;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}

static void enemies_step(void)
{
  for (u8 i=0;i<8;++i) {
    StageEnemy *e=&enemies[i];
    s16 dx=stage_player.x-e->x, dy=stage_player.y-e->y;
    if (!e->alive || e->hit_flash || dx < -180 || dx>180) continue;
    if (!strike[i] && kind[i]!=FLY) e->direction=dx>=0;
    if (kind[i]==LEAPER) { leap(i,dx); continue; }
    u8 t=age[i]++;
    if (kind[i]==FLY) {
      /* Animation $28: 44,45,46,45. */
      pose[i]=t<9?0:t<15?1:t<24?2:1;
      if (t>=30) age[i]=0;
      if (!(t&1)) e->x+=e->direction?1:-1;
      e->y=(records[2+source_id[i]*2]>>8)-16+flight[rise[i]++&127];
    } else if (kind[i]==BOW) {
      pose[i]=t<32?0:t<80?1:2;
      if (t==80 && !shot_dx) {
        shot_x=e->x+8+(dx<0?-16:16);
        shot_y=(e->y-24)*16;
        shot_fraction=0;
        shot_dx=dx>>2;
        if (!shot_dx) shot_dx=1;
        shot_dy=-96;
      }
      if (t>=96) age[i]=0;
    } else if (strike[i]) {
      /* $20: 11 updates of wind-up and 32 in the extended pose. */
      pose[i]=strike[i]<=11?3:4;
      s16 ahead=e->direction?dx:-dx;
      if (pose[i]==4 && ahead>=0 && ahead<=48 && dy>=-30 && dy<=24) hit(3);
      if (++strike[i]>43) { strike[i]=0; age[i]=0; }
    } else {
      pose[i]=t<16?0:t<26?1:t<42?2:1;
      if (t>=51) age[i]=0;
      if (dx>=-56 && dx<=56) strike[i]=1;
      else if (t&1) {
        u16 x=e->x+(dx<0?-1:1);
        u16 h=support(x+8);
        if (x>=e->left && x<=e->right && h && h>=e->y+8 && h<=e->y+24) {
          e->x=x; e->y=h-16;
        }
      }
    }
  }
  if (shot_dx) {
    /* $90A9 picks the pose before applying gravity, in 12.4 units. */
    arrow_pose=shot_dy<-28?0:shot_dy<0?1:shot_dy<28?2:3;
    shot_fraction+=shot_dx;
    shot_x+=shot_fraction>>4;
    shot_fraction&=15;
    shot_dy=shot_dy>=30?30:shot_dy==-6?1:shot_dy+6;
    shot_y+=shot_dy;
    s16 dx=shot_x-stage_player.x,dy=(shot_y>>4)-stage_player.y;
    if (dx < -256 || dx>256 || shot_y<0 || shot_y>224*16) shot_dx=0;
    else if (dx>=-2 && dx<=18 && dy>=-24 && dy<=16) { hit(2); shot_dx=0; }
  }
}

static void input(void)
{
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!campaign_lose_life()) return;
    reset();
    stage_combat.invulnerable=90;
  }
  stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
  if ((bios_joy1_hold&PAD_DOWN) && (bios_joy1_hit&PAD_B))
    stage_slide_start(&stage_player,stage_combat.facing);
  lifts_step();
  move();
  if (stage_combat.game_over) return;
  spawn();
  clock16=(clock16+1)&15;
  enemies_step();
  stage_items_attack(&stage_combat,enemies,(bios_joy1_hit&(PAD_A|PAD_C))!=0,
                     stage_player.x,stage_player.y,32,0,0,stage_player.slide_timer!=0);
  if (room==2) gate_step();
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                             &stage_player.slide_hit,campaign_items.power);

}

static void piece(u8 slot,u16 tile,s16 x,s16 y,u8 w,u8 h,u8 flip)
{
  bios_sprlist[slot].pos_x=128+x;
  bios_sprlist[slot].pos_y=128+y;
  bios_sprlist[slot].tile=tile;
  bios_sprlist[slot].width=w-1;
  bios_sprlist[slot].height=h-1;
  bios_sprlist[slot].h_flip=flip;
  bios_sprlist[slot].v_flip=0;
  bios_sprlist[slot].priority=1;
  bios_sprlist[slot].palette=2;
}

static void draw(u16 previous)
{
  u8 flip=!stage_combat.facing;
  u8 frame=previous==stage_player.x?0:1+((stage_player.x>>4)&1);
  if (stage_combat.attack_flash || stage_player.slide_timer) frame=3;
  u8 last=room==2?15:39;
  draw_actor(0,HERO+frame*48,stage_player.x-camera_x-(flip?40:8),
             stage_player.y-(stage_player.slide_timer?24:32),64,48,3,flip,
             !stage_combat.game_over && !(stage_combat.invulnerable&4),last);
  for (u8 slot=4;slot<=last;++slot) {
    bios_sprlist[slot].pos_y=0;
    bios_sprlist[slot].pos_x=0;
    bios_sprlist[slot].next=slot==last?0:slot+1;
  }
  for (u8 i=0;i<8;++i) {
    StageEnemy *e=&enemies[i];
    s16 x=e->x+8-camera_x,y=e->y+16;
    if (!e->alive || x < -48 || x>304 || (e->hit_flash&1)) continue;
    u8 slot=4+4*i, f=pose[i], mirror=!e->direction;
    if (kind[i]==LEAPER) {
      if (f>=6) piece(slot,976+252+(f-6)*8,x-16,y-16,4,2,0);
      else draw_actor(slot,976+42*f,x-(mirror?32:16),y-56,48,56,2,mirror,1,last);
    } else if (kind[i]==FLY)
      draw_actor(slot,WING+30*f,x-(mirror?21:27),y-40,48,40,2,mirror,1,last);
    else if (kind[i]==KNIGHT && f==4)
      draw_actor(slot,GUARD+104,x-(mirror?48:16),y-48,64,48,2,mirror,1,last);
    else {
      u16 tile=kind[i]==BOW?ARCHER+32*f:GUARD+24*f;
      u8 h=kind[i]==BOW || f==3?8:6;
      x-=kind[i]==BOW?(mirror?22:10):16;
      piece(slot,tile,x,y-h*8,4,4,mirror);
      piece(slot+1,tile+16,x,y-h*8+32,4,h-4,mirror);
    }
  }
  if (shot_dx) piece(last-3,1244+arrow_pose*8,shot_x-camera_x-16,(shot_y>>4)-8,4,2,shot_dx<0);
  for (u8 i=0;i<3;++i)
    if (!bell_delay && i*8<stage_combat.hp) piece(last-2+i,HEART,224+i*8,8,1,1,0);
  if (room==2) last=gate_draw();
  for (u8 i=0;i<lift_count;++i) {
    s16 x=lifts[i].x-camera_x-24;
    if (x<=-48 || x>=256) continue;
    bios_sprlist[last].next=last+1;
    ++last;
    piece(last,LIFT_TILE,x,lifts[i].y,4,2,0);
    bios_sprlist[last].next=last+1;
    ++last;
    piece(last,LIFT_TILE+8,x+32,lifts[i].y,2,2,0);
    bios_sprlist[last].next=0;
  }
  stage_items_draw(last,0,camera_x,0,256);
  bios_copy_sprlist();
}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  load_room();
  stage_scroll();
  draw(stage_player.x);
  bios_load_pal_update((Palette *)(castle_room+3));
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=CRAM_W;
  for (u8 i=0;i<64;++i) vdp_data_16=castle_room[4+i];
  while ((vdp_hvcounter_v&0xf8)!=0xe0) {}
  bios_vdp_disp_enable();
  for (;;) {
    bios_vblank_wait_default();
    u16 previous=stage_player.x;
    input();
    if (stage_items_game_over()) return;
    stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                     !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    stage_scroll();
    draw(previous);
    if (!stage_player.grounded || stage_combat.game_over) continue;
    if (room==2 ? bell_phase==3 && !bell_delay && stage_player.x>=176 : stage_player.x>=width-16) {
      u8 target=room==0?FILE_CASTLE2_MMD:room==1?FILE_CASTLE3_MMD:FILE_STAGE3B_MMD;
      bios_vdp_disp_disable();
      engine_transition_scene(target,target,room==1?40:120,
                              room==0?64:room==1?176:1984,&next_module);
      return;
    }
    if (bios_joy1_hit&PAD_START) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
