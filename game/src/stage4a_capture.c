/* STG4A-C: streamed rooms with half-speed background. */
#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
#define PHASE4_WORLD
#include "stage_pickups.h"
#include "stage4a_enemy_logic.h"
#include "stage4a_combat.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include <system.h>
#include <types.h>

extern u8 next_module;
extern const u16 phase4_room[];
extern u8 res_stage4a_sprites[];
#define PLAYER_TILE 640
#define ANIM_TILE (PLAYER_TILE + 50)
#define SKULL_ANIM_TILE (ANIM_TILE + 72)
#define COLUMN_ANIM_TILE (SKULL_ANIM_TILE + 32)
#define PROJECTILE_TILE (COLUMN_ANIM_TILE + 80)
static u16 camera_x;
static u8 anim_tick, player_moving;
static u8 skull_anim_tick[STAGE_ENEMY_MAX];
static u8 column_anim_tick;
static SkullMotion skull_motion;
static ColumnShot column_shots[STG4A_SHOTS];
static Stage4aSword swords[STG4A_SWORDS];
static u8 column_phase, column_timer, column_recovery;

StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];
static u16 width, sector, room, last_a, last_b, zone_base, defeated;
static const u16 *front,*rear;
static const u8 *heights;
static u8 jump_hold;
#define SPAWN_X 32
#define SCENE_ID next_module

static const vdp_reg stage_vdp_regs[]={
  VDP_REG_PL_SIZE|VDP_PL_W64|VDP_PL_H32,VDP_REG_MODE4,VDP_REG_MODE3,
  VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,0};

static void write_column(const u16 *map,u16 base,u16 x,u16 count)
{
  if (x>=count) return;
  vdp_ctrl_32=to_vdp_addr(base+2*(x&63))|VRAM_W;
  const u16 *p=map+28*x;
  for (u8 i=0;i<28;++i) vdp_data_16=*p++;
}

static void update_plane(const u16 *map,u16 base,u16 count,u16 col,u16 *last)
{
  if (col==*last) return;
  if (col==*last+1) write_column(map,base,col+32,count);
  else if (col+1==*last) write_column(map,base,col,count);
  else for (u16 x=col;x<=col+32;++x) write_column(map,base,x,count);
  *last=col;
}

static void stage_scroll(void)
{
  camera_x=stage_player.x>120?stage_player.x-120:0;
  if (camera_x>width-256) camera_x=width-256;
  vdp_ctrl_16=VDP_REG_AUTOINC|128;
  update_plane(front,BIOS_VDP_DEFAULT_PLANEA,width/8,camera_x/8,&last_a);
  update_plane(rear,BIOS_VDP_DEFAULT_PLANEB,width/16+16,camera_x/16,&last_b);
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=-camera_x;
  vdp_data_16=-(camera_x>>1);
}

static u16 support(u16 x)
{
  return heights[x>>3];
}

/* Combat routines operate in local 12.4 fixed point. Keep a separate
 * world origin to avoid overflowing the signed X at pixel 2048. */
/* Durations follow the reverse-order PCE animation lists. The trigger
 * ranges and velocities are approximations in local 12.4 coordinates. */
static u8 small_pose, large_pose, attack_age;
static void local_step(s16 px)
{
  StageEnemy *small=&stage_enemies[0], *large=&stage_enemies[1];
  if (small->alive && !small->hit_flash) {
    s16 dx=px-small->x;
    if (!skull_motion.awake && dx>=-100 && dx<=100) {
      skull_motion.awake=1;
      skull_motion.vx=dx<0?-16:16;
      skull_motion.vy=-60;
      skull_motion.timer=0;
    }
    if (skull_motion.awake) {
      u8 t=skull_motion.timer;
      if (sector==584) {
        /* $20, 48/49/4A/49 */
        small_pose=t<4?0:t<6?1:t<10?2:1;
        if (++skull_motion.timer>=12) skull_motion.timer=0;
        skull_motion.x+=skull_motion.vx;
        skull_motion.y+=skull_motion.vy;
        skull_motion.vy+=2;
        if (skull_motion.y>240*16) small->alive=0;
      } else {
        /* $22, 40/41/42 */
        small_pose=t<31?0:t<35?1:2;
        if (++skull_motion.timer>=50) skull_motion.timer=0;
        s16 nx=skull_motion.x + (t<31?0:skull_motion.vx);
        u16 floor=nx>=128 && nx<248*16?support(zone_base+nx/16):0;
        if (!floor || !stg4a_within(floor*16,skull_motion.y,8))
          skull_motion.vx=-skull_motion.vx;
        else { skull_motion.x=nx; skull_motion.y=floor*16; }
      }
      small->direction=skull_motion.vx>0;
      small->x=skull_motion.x/16-8;
      small->y=skull_motion.y/16-16;
    }
  }
  if (large->alive && !large->hit_flash) {
    s16 dx=px-large->x;
    if (!attack_age) large->direction=dx>=0;
    if (sector==584) {
      /* $1D idle and $1E thrust. */
      if (!attack_age && dx>=-80 && dx<=80) attack_age=1;
      if (attack_age) {
        large_pose=attack_age<=16?0:attack_age<=21?3:attack_age<=24?4:5;
        if (large_pose==5 && stg4a_within((stage_player.y-4)*16,(large->y-2)*16,22)
            && (large->direction?dx:-dx)>=16 && (large->direction?dx:-dx)<=58)
          stg4a_player_damage(&stage_combat,3);
        if (++attack_age>56) attack_age=0;
      } else {
        u8 t=column_timer;
        large_pose=t<11?0:t<19?1:t<30?2:1;
        if (++column_timer>=38) column_timer=0;
      }
    } else {
      /* $1C winds up for five updates and holds the casting pose for 64. */
      if (!attack_age && dx>=-144 && dx<=144) attack_age=1;
      large_pose=attack_age>5;
      if (attack_age==6) {
        ColumnShot *shot=&column_shots[0];
        shot->vx=large->direction?36:-36;
        shot->x=(large->x+8+(large->direction?24:-24))*16;
        shot->y=(large->y+8)*16;
        shot->active=1;
      }
      if (attack_age && ++attack_age>69) attack_age=0;
    }
  }
  ColumnShot *shot=&column_shots[0];
  if (shot->active) {
    shot->x+=shot->vx;
    if (shot->x < -256 || shot->x>4352) shot->active=0;
  }
}

static u16 defeated_large;
static void encounter(u16 base)
{
  zone_base=base;
  small_pose=large_pose=attack_age=0;
  u8 pattern=((base>>8)+room+(sector-544)/8)&3;
  u16 x0=pattern?112:72, x1=pattern?192:160;
  while (!support(base+x1+8) && x1<232) x1+=8;
  u16 y0=support(base+x0+8),y1=support(base+x1+8);
  if (!y0) y0=144;
  stage_enemies[0]=(StageEnemy){x0,y0-16,0,240,8,pattern<2 && !(defeated&(1u<<(base>>8))),1,0};
  stage_enemies[1]=(StageEnemy){x1,y1-16,x1,x1,212,y1 && (pattern==2 || (!base && !pattern)),0,0};
  if (sector!=544) {
    stage_enemies[1].hp=12;
    if (defeated_large&(1u<<(base>>8))) stage_enemies[1].alive=0;
  }
  skull_anim_tick[0]=skull_anim_tick[1]=9;
  column_anim_tick=11;
  skull_motion.x=(x0+8)*16;
  skull_motion.y=y0*16;
  skull_motion.vx=skull_motion.vy=0;
  skull_motion.awake=skull_motion.pause=skull_motion.timer=0;
  column_phase=column_timer=column_recovery=0;
  for (u8 i=0;i<STG4A_SHOTS;++i) column_shots[i].active=0;
  for (u8 i=0;i<STG4A_SWORDS;++i) swords[i].life=0;
}

static void reset(void)
{
  stage_player=(StagePhysics){SPAWN_X,support(SPAWN_X+8)-16,0,1,0,0,0};
  stage_combat_init(&stage_combat,stage_enemies,0,0,0,240,0,0,0,240);
  stage_combat.hp=campaign_items.hp;
  jump_hold=anim_tick=player_moving=0;
  last_a=last_b=999;
  encounter(0);
}

static void stage_load(void)
{
  width=phase4_room[0]; sector=phase4_room[1]; room=phase4_room[2];
  front=phase4_room+68+640*16;
  rear=front+28*(width/8);
  heights=(const u8 *)(rear+28*(width/16+16));
  bios_load_pal_update((Palette *)(phase4_room+3));
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(phase4_room+68),640*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  /* Actor frames are contiguous in stage4a_capture_res.s. */
  bios_dma_xfer_word_ram(to_vdp_addr(PLAYER_TILE*32),res_stage4a_sprites,238*16);
  if (sector!=544) {
    const u8 *actors=heights+width/8;
    if (sector==584) {
      bios_dma_xfer_word_ram(to_vdp_addr(448*32),actors,192*16);
      asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
      actors+=192*32;
    }
    bios_dma_xfer_word_ram(to_vdp_addr(762*32),actors,sector==584?192*16:152*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  }
  defeated=defeated_large=0;
  reset();
  if (engine_resume_position(SCENE_ID,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16 || !support(stage_player.x+8)) reset();
    else {
      stage_player.y=support(stage_player.x+8)-16;
      encounter(stage_player.x&0xff00);
    }
  }
  stage_items_begin(sector==544?FILE_STAGE4A_MMD:sector==584?FILE_STAGE4B_MMD:FILE_STAGE4C_MMD,
                    &stage_combat.hp);
  phase4_shift=room*3;
  /* Place pickups on the approaches to jumps and on stable landings. */
  static const u16 positions[][3]={
    {800,1568,2224},{752,1408,2112},
    {760,1568,2296},{768,1536,2304},{384,768,1152},
    {1112,2088,3072},{528,1016,1624},{688,1280,2072}
  };
  for (u8 i=0;i<3;++i) {
    u16 x=positions[room+(sector==544?0:sector==584?2:5)][i];
    phase4_pickups[i]=(StagePickup){x,support(x)-8,i==1?ITEM_POWER:ITEM_RECOVER,0,0};
  }
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  s16 x=p->x,feet=p->y+16;
  if (bios_joy1_hold&PAD_LEFT) x-=2;
  if (bios_joy1_hold&PAD_RIGHT) x+=2;
  if (x<0) x=0;
  if (x>width-16) x=width-16;
  if (p->grounded && (bios_joy1_hit&PAD_B)) jump_hold=18;
  if (jump_hold && (bios_joy1_hold&PAD_B)) { p->vy=-20; --jump_hold; }
  else jump_hold=0;
  if (p->vy<24) p->vy+=2;
  s16 step=p->vy/4, dest=feet+(step?step:1);
  s16 floor=support(x+8);
  if (p->grounded && floor && feet>floor+8) {
    x=p->x;
    floor=support(x+8);
  }
  if (floor && step>=0 && feet<=floor+8 && (dest>=floor || (p->grounded && floor<=feet+8))) {
    dest=floor; p->grounded=1; p->vy=0;
  } else p->grounded=0;
  if (dest<48) { dest=48; p->vy=0; jump_hold=0; }
  if (dest>232) { stage_combat.hp=0; stage_combat_set_dead(&stage_combat,1); }
  p->x=x; p->y=dest-16;
}

static void stage_input(void)
{
  u16 previous_x=stage_player.x;
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!campaign_lose_life()) return;
    reset();
    stage_combat.invulnerable=90;
  }
  stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
  move();
  if ((stage_player.x&0xff00)!=zone_base) encounter(stage_player.x&0xff00);
  u16 local_x=stage_player.x-zone_base;

  player_moving = stage_player.x != previous_x;
  if (player_moving) ++anim_tick;
  {
    if (sector!=544) local_step(local_x);
    else {
      if (stage_enemies[0].alive && !stage_enemies[0].hit_flash)
        stg4a_skull_step(&skull_motion, local_x+8, stage_player.y+16);
      else if (skull_motion.pause) --skull_motion.pause;
      stage_enemies[0].x=skull_motion.x/16-8;
      stage_enemies[0].y=skull_motion.y/16-16;
      if (skull_motion.vx) stage_enemies[0].direction=skull_motion.vx>0;
      if (stage_enemies[1].alive && !stage_enemies[1].hit_flash) {
        if (!column_recovery && stage_enemies[1].hp < 200) {
          stage_enemies[1].hp=212; column_recovery=1; column_timer=120;
        } else if (column_recovery && column_timer && !--column_timer) {
          if (column_recovery==1) { column_recovery=2; column_timer=60; }
          else { column_recovery=0; column_phase=0; }
        }
      }
      if (!stage_combat.game_over) {
        stg4a_column_step(column_shots, &column_phase, &column_timer,
                          stage_enemies[1].x+8, stage_enemies[1].y+16,
                          stage_enemies[1].alive && !column_recovery &&
                          !stage_enemies[1].hit_flash);
      }
    }
    u8 attack = (bios_joy1_hit & (PAD_A | PAD_C)) != 0;
    u8 damage = 3 + campaign_items.power;
    u8 magic = 0;
    if (attack && stage_spell_input()) {
      for (u8 i = 0; stage_combat.attack_cooldown <= 1 && i < STG4A_SWORDS; ++i)
        if (!swords[i].life) { magic = stage_items_cast(stage_player.x + 8, stage_player.y); break; }
      attack = magic != 0;
      if (magic == ITEM_FIRE || magic == ITEM_THUNDER) damage += 2;
    }
    stg4a_combat_step_tuned(&stage_combat, stage_enemies, &skull_motion, column_shots,
                            swords, local_x, stage_player.y, attack, column_recovery,
                            damage, campaign_items.speed ? 7 : 10, magic == ITEM_ICE, sector==544?40:24);
  }
  {
    u8 i;
    for (i=0; i<STAGE_ENEMY_MAX; ++i) {
      if (stage_enemies[i].alive && (i != 0 || skull_motion.awake) && ++skull_anim_tick[i] >= 10)
        skull_anim_tick[i] = 0;
    }
  }
  if (stage_enemies[1].alive && ++column_anim_tick >= 12)
    column_anim_tick = 0;
  if (!stage_enemies[1].alive) defeated_large |= 1u << (zone_base>>8);
  if (!stage_enemies[0].alive) defeated |= 1u << (zone_base>>8);
}

static void piece(u8 slot,s16 x,s16 y,u16 tile,u8 w,u8 h,u8 flip)
{
  if (x>=256 || x<=-32 || y>=224 || y<=-32) return;
  bios_sprlist[slot].tile=tile;
  bios_sprlist[slot].palette=2;
  bios_sprlist[slot].h_flip=flip;
  bios_sprlist[slot].width=w-1;
  bios_sprlist[slot].height=h-1;
  bios_sprlist[slot].pos_x=128+x;
  bios_sprlist[slot].pos_y=128+y;
}

static void local_draw(void)
{
  StageEnemy *a=&stage_enemies[0], *b=&stage_enemies[1];
  s16 origin=zone_base-camera_x+8;
  if (a->alive && skull_motion.awake && !(a->hit_flash&1)) {
    s16 x=origin+a->x,y=a->y+16;
    if (sector==584) {
      u16 tile=882+small_pose*24;
      y-=small_pose==2?24:16;
      piece(2,x-(a->direction?32:0),y,tile,4,4,!a->direction);
      piece(12,x-(a->direction?0:16),y,tile+16,2,4,!a->direction);
    } else piece(2,x-16,y-32,866+small_pose*16,4,4,!a->direction);
  }
  if (b->alive && !(b->hit_flash&1)) {
    u8 flip=sector==584?!b->direction:b->direction;
    s16 x=origin+b->x, y=b->y-32;
    u16 tile;
    if (sector==584) {
      tile=large_pose<4?448+48*large_pose:762+60*(large_pose-4);
      x-=flip?40:24;
    } else {
      tile=762+48*large_pose;
      x-=32;
    }
    for (u8 j=0;j<2;++j) {
      s16 left=x+32*(j^flip);
      piece(3+2*j,left,y,tile+24*j,4,4,flip);
      piece(4+2*j,left,y+32,tile+24*j+16,4,2,flip);
    }
    if (sector==584 && large_pose>=4) {
      piece(10,flip?x-16:x+64,y,tile+48,2,4,flip);
      piece(11,flip?x-16:x+64,y+32,tile+56,2,2,flip);
    }
  }
  if (column_shots[0].active)
    piece(13,origin-16+column_shots[0].x/16,column_shots[0].y/16-8,
          858+((attack_age&2)?4:0),2,2,0);
}

static void player_draw(void)
{
  u8 i;
  u16 player_frame = PLAYER_TILE;
  if (stage_combat.attack_flash) player_frame = ANIM_TILE + 48;
  else if (player_moving) player_frame = ANIM_TILE + ((anim_tick & 8) ? 24 : 0);
  /* The collision body stays 16x16; place the 32x48 art around its feet. */
  for (i=0; i<10+STG4A_SHOTS; ++i) {
    bios_sprlist[i].pos_x=0; bios_sprlist[i].pos_y=0;
    bios_sprlist[i].palette=3; bios_sprlist[i].priority=1;
    bios_sprlist[i].h_flip=0;
    bios_sprlist[i].next=(i==9+STG4A_SHOTS) ? 0 : i+1;
  }
  for (i=0; i<2; ++i) {
    bios_sprlist[i].tile=player_frame+(i ? 16 : 0);
    bios_sprlist[i].h_flip = !stage_combat.facing;
    bios_sprlist[i].width=3; bios_sprlist[i].height=i ? 1 : 3;
    if (!stage_combat.game_over && !(stage_combat.invulnerable & 4)) {
      bios_sprlist[i].pos_x=128 + stage_player.x - camera_x - 8;
      bios_sprlist[i].pos_y=128 + stage_player.y - 32 + (i ? 32 : 0);
    }
  }
  if (sector!=544) local_draw();
  else {
    {
      u8 slot=2;
      /* STG4A animation 0x1F: frame 33 then 34, five updates each. */
      bios_sprlist[slot].tile=SKULL_ANIM_TILE + (skull_anim_tick[0] < 5 ? 0 : 16);
      bios_sprlist[slot].palette=2;
      bios_sprlist[slot].h_flip = !stage_enemies[0].direction;
      bios_sprlist[slot].width=3; bios_sprlist[slot].height=3;
      if (stage_enemies[0].alive && skull_motion.awake && !(stage_enemies[0].hit_flash & 1)) {
        bios_sprlist[slot].pos_x=128 + stage_enemies[0].x + zone_base - camera_x - 8;
        bios_sprlist[slot].pos_y=128 + stage_enemies[0].y - 16;
      }
    }
    for (i=0; i<3; ++i) {
      u8 slot=3+i;
      bios_sprlist[slot].tile=COLUMN_ANIM_TILE + (column_anim_tick < 6 ? 0 : 40)
                             + (i==0 ? 0 : i==1 ? 16 : 32);
      bios_sprlist[slot].palette=2;
      bios_sprlist[slot].width=3; bios_sprlist[slot].height=i==2 ? 1 : 3;
      if (stage_enemies[1].alive && !(stage_enemies[1].hit_flash & 1)) {
        bios_sprlist[slot].pos_x=128 + stage_enemies[1].x + zone_base - camera_x - 8;
        bios_sprlist[slot].pos_y=128 + stage_enemies[1].y - 64 + i*32;
      }
    }
    for (i=0; i<STG4A_SHOTS; ++i) {
      u8 slot=10+i;
      bios_sprlist[slot].tile=PROJECTILE_TILE;
      bios_sprlist[slot].palette=2;
      bios_sprlist[slot].width=1; bios_sprlist[slot].height=1;
      if (column_shots[i].active) {
        bios_sprlist[slot].pos_x=128 + column_shots[i].x/16 + zone_base - camera_x - 8;
        bios_sprlist[slot].pos_y=128 + column_shots[i].y/16 - 8;
      }
    }
    bios_sprlist[6].tile=PLAYER_TILE+49;
    bios_sprlist[6].width=0; bios_sprlist[6].height=0;
    if (stage_combat.attack_flash && !stage_combat.game_over) {
      bios_sprlist[6].pos_x=128 + stage_player.x - camera_x +
                            (stage_combat.facing ? 16 : -16);
      bios_sprlist[6].pos_y=128 + stage_player.y;
    }
  }
  for (i=0; i<3; ++i) {
    u8 slot=7+i;
    bios_sprlist[slot].tile=PLAYER_TILE+48;
    bios_sprlist[slot].width=0; bios_sprlist[slot].height=0;
    if (i*8 < stage_combat.hp) {
      bios_sprlist[slot].pos_x=128+224+i*8;
      bios_sprlist[slot].pos_y=136;
    }
  }
  u8 last=9+STG4A_SHOTS;
  for (i=0;i<STG4A_SWORDS;++i)
    if (swords[i].life)
      last=stage_items_sprite(last,swords[i].x/16+zone_base-camera_x-4,swords[i].y/16-4,ITEM_SPARK,256);
  stage_items_draw(last, 0, camera_x, 0, 256);
  bios_copy_sprlist();
}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  stage_load();
  stage_items_upload();
  stage_scroll();
  player_draw();
  bios_vblank_wait_default();
  while ((vdp_hvcounter_v & 0xf8) != 0xe0) {}
  bios_vdp_disp_enable();

  for (;;)
  {
    bios_vblank_wait_default();
    stage_input();
    if (stage_items_game_over()) return;
    stage_items_tick(0, stage_player.x + 8, stage_player.y + 16, &stage_combat.hp,
                     !stage_combat.game_over, stage_combat.facing, stage_combat.attack_flash);
    stage_scroll();
    player_draw();

    if (stage_combat.game_over || !stage_player.grounded) continue;
    if (stage_player.x>=width-32) {
      static const u8 next[]={FILE_STAGE4A2_MMD,FILE_STAGE4B_MMD,FILE_STAGE4B2_MMD,
        FILE_STAGE4B3_MMD,FILE_STAGE4C_MMD,FILE_STAGE4C2_MMD,FILE_STAGE4C3_MMD,FILE_TOWER_MMD};
      u8 target=next[room+(sector==544?0:sector==584?2:5)];
      bios_vdp_disp_disable();
      engine_transition_scene(target,target,32,target==FILE_TOWER_MMD?2496:128,&next_module);
      return;
    }

    if (bios_joy1_hit & PAD_START)
    {
      engine_save_position(SCENE_ID, stage_player.x, stage_player.y);
      next_module = FILE_GAME_MMD;
      return;
    }
  }
}
