/* STG5A horizontal rooms. Each column stores 28 words so the VDP can
 * replace one off-screen column per eight pixels of camera travel. */
#include "shared.h"
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 5
#define GALLERY_ROOM 1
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
static u16 width,camera_x,last_col,tick;
static u8 walk,final_room,boss_palette;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[STAGE_ENEMY_MAX];
static u16 drip_state[3];
static u8 drip_age[3];
static const u16 *drips;
#define KNIGHT_TILE 976
#define KNIGHT_COUNT 2
#define knight_camera_x camera_x
#define knight_camera_y 0
static u8 knight_floor(s16 x,s16 y) { return x>=0 && x<width && floor_y[x]==y; }
#include "stg5_knights.h"
#define BAR_TILE 888
#define BAR_COUNT 4
#include "stg5_bars.h"
static s16 lift_q4[3];
static s8 lift_speed[3];
static u8 lift_pose[3];
#include "glames.h"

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
  if (duel) camera_x=1280;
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
  if (final_room) {
    enemies[0].alive=enemies[1].alive=0;
    for (u8 i=0;i<3;++i) {
      drip_age[i]=1;
      drip_state[i]=0;
    }
  }
  knight_seed=0x7a16;
  if (!final_room) for (u8 i=0;i<2;++i) {
    s16 x=((const u16 *)(floor_y+3078))[i];
    enemies[i]=(StageEnemy){x-8,160,x*2,x,20,1,0,0};
    knight_frame[i]=41;
    knight_recovery[i]=0;
    knight_age[i]=knight_block[i]=0;
  }
  for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+2+i;
    e->alive=!final_room;
    if (final_room) continue;
    e->x=((const u16 *)(floor_y+3072))[i]-8;
    e->y=272;
    e->hp=2;
    e->hit_flash=0;
    lift_speed[i]=lift_pose[i]=0;
    lift_q4[i]=0;
  }
  warning=duel=clearing=boss_pose=spell=attack_age=0;
  last_col=999;
  glames_reset_shots();
  walk=jump_extend=0;
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  u16 keys=clearing?0:bios_joy1_hold;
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
  if (duel && x<1280) x=1280;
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



/* STG5A $9A88. Start within two character cells. Compare the high
 * position bytes before moving, then retract at 1.5 pixels per tick. */
static void pits(void)
{
  for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+2+i;
    if (!e->alive || e->hit_flash) continue;
    if (++lift_pose[i]>=15) lift_pose[i]=0;
    s16 dx=stage_player.x-e->x;
    if (!lift_speed[i]) {
      if (dx>=-32 && dx<32) lift_speed[i]=-64;
    } else if (lift_speed[i]<0 && ((stage_player.y+16)>>4)>=((e->y+32)>>4)+2) {
      lift_speed[i]=24;
    } else if (lift_speed[i]>0 && lift_q4[i]>=0) {
      lift_speed[i]=0;
    } else lift_q4[i]+=lift_speed[i];
    e->y=272+(lift_q4[i]>>4);
  }
}

static void encounter(void)
{
  if (!final_room) { pits(); knights(); return; }
  if (!duel && stage_player.x>=1300 && stage_player.grounded) {
    enemies[0]=(StageEnemy){1432,160,2864,0,BOSS_HP,1,0,0};
    /* Nizetti restores life at $9D99 before the duel. */
    campaign_items.hp=stage_combat.hp=ITEM_HP_MAX;
    orbit_mask=0;
    knight_seed=0x7a16;
    action_tick=retaliation=0;
    opening=1;
    spell=1;
    duel=1;
    camera_x=1280;
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    glames_text(1);
  }
  if (duel) { glames_step(); return; }
  for (u8 i=0;i<3;++i) {
    s16 dx=drips[2*i]-stage_player.x-8;
    if (dx>144 || dx< -144) {
      drip_age[i]=1;
      drip_state[i]=0;
      continue;
    }
    u8 low=drips[2*i+1]==176;
    drip_state[i]=drips[6+512+(low?211:0)+drip_age[i]];
    if (++drip_age[i]==(low?237:211)) drip_age[i]=0;
  }
}

static u8 draw_drops(void)
{
  /* Frames 90, 92 and 94 mirror the previous sprite. */
  static const u16 tiles[]={784,788,788|0x800,792,792|0x800,796,796|0x800,800,804,808,812};
  u8 last=3;
  bios_sprlist[last].next=0;
  for (u8 i=0;i<3;++i) {
    s16 x=drips[2*i]-camera_x-8;
    u8 frame=drip_state[i]&127;
    if (frame<88 || frame>98 || x<=-16 || x>=256) continue;
    bios_sprlist[last].next=last+1;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
    sat[0]=128+(drip_state[i]>>8)-16;
    sat[1]=0x0500;
    sat[2]=0xc000|tiles[frame-88];
    sat[3]=128+x;
  }
  return last;
}

static void draw(void)
{
  scroll();
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk);
  u8 flip=!stage_combat.facing;
  draw_actor(0,352+frame*48,stage_player.x-camera_x-(flip?40:8),stage_player.y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),7);
  u8 last=!final_room?draw_knights():duel?glames_draw():draw_drops();
  if (!final_room) for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+2+i;
    s16 x=e->x-camera_x-8;
    if (!e->alive || x<=-32 || x>=256 || e->y>=240 || (e->hit_flash&1)) continue;
    bios_sprlist[last].next=last+1;
    for (u8 j=0;j<2;++j) {
      volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
      sat[0]=128+e->y-16+32*j;
      sat[1]=(j?0x0d00:0x0f00)|(j?0:last+1);
      sat[2]=0xc000|(816+24*(lift_pose[i]/5)+16*j);
      sat[3]=128+x;
    }
  }
  if (!final_room && stage_player.x>2160) last=draw_bars(last,camera_x,0);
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
  bios_dma_xfer_word_ram(to_vdp_addr(352*32),actors,464*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)(art+65+352*16),64*28);
  if (final_room) {
    drips=(const u16 *)(floor_y+1536);
    bios_dma_xfer_word_ram(to_vdp_addr(784*32),(u8 *)(drips+6),32*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    glames_load();
  }
  else {
    load_bars((const u16 *)(floor_y+3082+364*32));
    bios_dma_xfer_word_ram(to_vdp_addr(816*32),(u8 *)(floor_y+3082),72*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    bios_dma_xfer_word_ram(to_vdp_addr(976*32),(u8 *)(floor_y+3082+72*32),292*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  }
  reset();
  tick=0;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    u16 y=floor_y[stage_player.x+8];
    if (y) stage_player.y=y-16;
    else reset();
  }
  stage_items_begin(next_module,&stage_combat.hp);
  stage_items_upload();
  if (final_room && stage_player.x>=1300) stage_player.x=1298;
  encounter();
  draw();
  phase2_reveal((Palette *)art);
  for (;;) {
    bios_vblank_wait_default();
    ++tick;
    u8 bank=duel?(enemies[0].hit_flash>3?2:1):0;
    if (bank!=boss_palette) {
      vdp_ctrl_16=VDP_REG_AUTOINC|2;
      vdp_ctrl_32=to_vdp_addr(64)|CRAM_W;
      for (u8 i=0;i<16;++i)
        vdp_data_16=bank==2?0xeee:bank?glames[i]:art[33+i];
      boss_palette=bank;
    }
    if (warning) {
      if (!--notice || (bios_joy1_hit&(PAD_A|PAD_C|PAD_START))) {
        if (warning==4) {
          glames_text(0);
          bios_vdp_disp_disable();
          engine_stop_cdda();
          next_module=FILE_ENDING_FIRST;
          return;
        }
        glames_text(warning<3?warning+1:0);
      }
      draw();
      continue;
    }
    if (clearing) {
      if (!stage_player.grounded) move();
      if (!--clearing) glames_text(4);
      draw();
      continue;
    }
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        stage_items_lose_life();
        if (stage_items_game_over()) return;
        reset();
        encounter();
      }
      draw();
      continue;
    }
    /* move consumes the final slide tick before the hazard pass. */
    u8 sliding=stage_player.slide_timer;
    move();
    encounter();
    if (warning) { draw(); continue; }
    u8 attack=(bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    u8 boss_before=enemies[0].hp;
    stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                       32,112,0,stage_player.slide_timer!=0);
    if (stage_player.slide_timer)
      stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                               &stage_player.slide_hit,campaign_items.power);
    if (duel && enemies[0].hp && enemies[0].hp<boss_before) {
      ++retaliation;
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_HIT);
    }
    /* Estimated handoff on depletion. Scale the disc HP (80,100) by four. */
    if (duel && opening && !enemies[0].alive && !stage_combat.game_over) {
      opening=0;
      glames_reset_shots();
      orbit_mask=0;
      action_tick=attack_age=0;
      knight_seed=0x7a16;
      flight.x=160*16;
      flight.y=176*16;
      new_course=1;
      enemies[0]=(StageEnemy){1432,160,0,0,25,1,stage_player.x>1432,0};
    }
    if (duel && !enemies[0].alive && !stage_combat.game_over) {
      stage_combat.attack_flash=0;
      clearing=60;
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_HIT);
    }
    if (!final_room && stage_player.x>2160) bar_contact(sliding || stage_player.slide_timer);
    stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                     !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    draw();
    if (!final_room && stage_player.grounded && stage_player.x>=width-32 && !stage_combat.game_over) {
      bios_vdp_disp_disable();
      engine_transition_scene(FILE_TOWER2_MMD,FILE_TOWER2_MMD,32,2496,&next_module);
      return;
    }
    if ((bios_joy1_hit&PAD_START) && !stage_combat.game_over && stage_player.grounded) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
