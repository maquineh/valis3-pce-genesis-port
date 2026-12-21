/* STG2B: the forest approach and the crossing to the tower. */
#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
#define FOREST_WORLD
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include "phase2_motion.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include <system.h>
#include <types.h>
#include "phase2_actor.h"
#include "story_font.h"

extern u8 next_module;
extern const u16 path_room[],lake_cham[];
extern u8 path_actors[],lake_actors[];
enum { HERO=256, FOE=688, FERRYMAN=688, HULL=796, LEAP=852, FONT=1000, LEAP_TAIL=1072 };
static u16 width,room,camera_x,last_a,last_b,boat,cleared;
static const u16 *front,*rear;
static const u8 *heights;
static u8 jump_hold,walk_tick,age,section,choice,cham,boarding,pose;
static s16 shot_x,shot_y,shot_dx;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[2];
#include "streamed_corridor.h"

static void panel(void)
{
  /* Abridged from the STG2B passage starting near +$0AA0. */
  static const char *const text[][3]={
    {"FERRYMAN","ONLY MY BOAT CAN REACH THE","TOWER. MONSTERS LIVE HERE."},
    {"YUKO","MY SISTER IS A PRISONER","THERE. PLEASE TAKE US."},
    {"FERRYMAN","I HAVE ROOM FOR JUST ONE","OF YOU. WHO WILL COME?"},
    {"CHOOSE A PASSENGER","   > YUKO        CHAM","LEFT OR RIGHT       A TO BOARD"},
    {"CHOOSE A PASSENGER","     YUKO      > CHAM","LEFT OR RIGHT       A TO BOARD"}
  };
  u8 page=boarding==4?3+choice:boarding-1;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
  for (u8 y=0;y<7;++y) {
    const char *line=y&1?text[page][y>>1]:"";
    for (u8 x=0;x<32;++x) {
      u8 c=x>=1 && *line?*line++:' ';
      vdp_data_16=0xe000|(FONT+c-' ');
    }
  }
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
}

static void passenger(void)
{
  if (!cham) return;
  bios_vdp_disp_disable();
  bios_dma_xfer_word_ram(to_vdp_addr(HERO*32),(u8 *)(lake_cham+16),240*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(96)|CRAM_W;
  for (u8 i=0;i<16;++i) vdp_data_16=lake_cham[i];
  bios_vdp_disp_enable();
}

static void encounter(u8 index)
{
  section=index; age=pose=0;
  if (room) {
    const u8 *sites=lake_actors+452*32;
    while (index<7 && 16*sites[index]+16<boat) ++index;
    section=index;
    enemies[0].alive=0;
  } else {
    u16 x=512*index+214;
    u16 h=support(x+8);
    while (!h && x<width-24) { x+=8; h=support(x+8); }
    enemies[0]=(StageEnemy){x,h-16,x-64,x+64,3,!(cleared&(1u<<index)),0,0};
  }
  enemies[1].alive=0;
  shot_dx=0;
}

static void reset(void)
{
  stage_player=(StagePhysics){32,support(40)-16,0,1,0,0,0};
  stage_combat_init(&stage_combat,enemies,0,0,0,0,0,0,0,0);
  stage_combat.hp=campaign_items.hp;
  jump_hold=walk_tick=0;
  last_a=last_b=999;
  boat=32;
  encounter(0);
}

static void load(void)
{
  width=path_room[0]; room=path_room[2];
  front=path_room+68+256*16;
  rear=front+28*(width/8);
  heights=(const u8 *)(rear+28*(width/16+16));
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(path_room+68),256*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(HERO*32),path_actors,432*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(FOE*32),room?lake_actors:path_actors+432*32,
                         room?260*16:144*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  if (room) {
    /* Split the six poses around pickups and the dialogue font. */
    bios_dma_xfer_word_ram(to_vdp_addr(LEAP_TAIL*32),lake_actors+260*32,192*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    for (u8 i=0;i<='Z'-' ';++i) {
      vdp_ctrl_32=to_vdp_addr((FONT+i)*32)|VRAM_W;
      for (u8 y=0;y<8;++y) {
        u8 bits=caption_font[i][y];
        if (i=='>'-' ') bits=y<4?16>>y:2<<(y-4);
        u32 pixels=0;
        for (u8 x=0;x<8;++x) pixels=(pixels<<4)|((bits&(64>>x))?15:14);
        vdp_data_32=pixels;
      }
    }
  }
  cleared=0;
  reset();
  choice=cham=next_module==FILE_LAKE_CHAM_MMD;
  boarding=room;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16 || !support(stage_player.x+8)) reset();
    else {
      if (room && (stage_player.y==144 || cham)) {
        boarding=0;
        boat=stage_player.x;
      }
      stage_player.y=support(stage_player.x+8)-16;
      encounter(room?0:stage_player.x>>9);
    }
  }
  stage_items_begin(FILE_STAGE2B_MMD,&stage_combat.hp);
  corridor_shift=room?3:0;
  for (u8 i=0;i<3;++i) {
    u16 x=(width/4)*(i+1);
    while (x<width-16 && !support(x)) x+=8;
    corridor_pickups[i]=(StagePickup){x,support(x)-12,i==1?ITEM_POWER:ITEM_RECOVER,0,0};
  }
  stage_items_upload();
}

static void hurt(void)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.hp=stage_combat.hp>3?stage_combat.hp-3:0;
  stage_combat.invulnerable=60;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}

static void enemy_step(void)
{
  StageEnemy *e=enemies;
  if (room) {
    const u8 *sites=lake_actors+452*32;
    if (section>=7) return;
    u16 x=16*sites[section];
    if (!age) {
      if (boat+80<x) return;
      *e=(StageEnemy){x,176,x,x,sites[7],1,0,0};
    } else if (!e->alive || age>=48) {
      e->alive=age=0;
      ++section;
      return;
    }
    /* $584D, class $14. Half-pixel acceleration, then a 2.5px descent. */
    s16 t=age++;
    pose=t<7?0:t<15?1:t<29?2:t<37?3:t<44?4:5;
    static const u8 heights_q0[48]={
      176,169,162,155,149,144,139,134,130,127,124,121,
      119,118,117,116,117,118,119,121,124,126,129,131,
      134,136,139,141,144,146,149,151,154,156,159,161,
      164,166,169,171,174,176,179,181,184,186,189,191
    };
    e->y=heights_q0[t];
    return;
  }
  s16 dx=stage_player.x-e->x;
  if (e->alive && !e->hit_flash && dx>=-192 && dx<=192) {
    e->direction=dx>0;
    u8 t=age++;
    /* $22: 3A,3B,3C,3B for 12,10,12,10 updates. */
    pose=t<12?1:t<22?2:t<34?0:2;
    if (t>=43) age=0;
    if (t==12 && !shot_dx) {
      shot_x=e->x+8; shot_y=e->y;
      shot_dx=dx<0?-3:3;
    }
    if ((t&1) && (dx<-36 || dx>36)) {
      u16 x=e->x+(dx>0?1:-1);
      u16 y=support(x+8);
      if (x>=e->left && x<=e->right && y && y>=e->y+8 && y<=e->y+24) {
        e->x=x; e->y=y-16;
      }
    }
  }
  if (shot_dx) {
    shot_x+=shot_dx;
    s16 x=shot_x-stage_player.x, y=shot_y-stage_player.y;
    if (x < -180 || x>180) shot_dx=0;
    else if (x>=-3 && x<=19 && y>=-20 && y<=16) { hurt(); shot_dx=0; }
  }
}

static void input(void)
{
  if (boarding) {
    if (boarding==4 && (bios_joy1_hit&(PAD_LEFT|PAD_RIGHT))) {
      choice=(bios_joy1_hit&PAD_RIGHT)!=0;
      panel();
    } else if (bios_joy1_hit&(PAD_A|PAD_B|PAD_C|PAD_START)) {
      if (boarding<4) { ++boarding; panel(); }
      else {
        cham=choice; boarding=0;
        vdp_ctrl_16=VDP_REG_WIN_VPOS;
        passenger();
      }
    }
    return;
  }
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!campaign_lose_life()) return;
    reset();
    stage_combat.invulnerable=90;
  }
  u16 previous=stage_player.x;
  stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
  if (!room && (bios_joy1_hold&PAD_DOWN) && (bios_joy1_hit&PAD_B))
    stage_slide_start(&stage_player,stage_combat.facing);
  if (room && boat<width-48) { boat+=2; stage_player.x+=2; }
  move();
  if (room) {
    if (stage_player.x>boat+32) stage_player.x=boat+32;
    if (stage_player.x<boat-20) stage_player.x=boat-20;
  }
  if (stage_combat.game_over) return;
  if (!room && stage_player.x>>9!=section) encounter(stage_player.x>>9);
  if (stage_player.x==previous+(room?2:0)) walk_tick=0;
  else if (++walk_tick>48) walk_tick=1;
  enemy_step();
  u8 attack=(bios_joy1_hit&(PAD_A|PAD_C))!=0;
  u8 old=stage_combat.hp;
  u8 hit;
  if (cham && !stage_spell_input()) {
    /* A constant tail can become a longword at an odd stack address on 68000. */
    volatile StageAttackStyle whip;
    whip.damage=campaign_items.power;
    whip.cooldown=16; whip.reach=62; whip.contact_damage=3;
    whip.sweep=0; whip.freeze=0;
    hit=stage_combat_step_tuned(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                                32,144,0,0,whip);
  } else hit=stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                                32,144,0,stage_player.slide_timer!=0);
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                             &stage_player.slide_hit,campaign_items.power);
  if (!room && !enemies[0].alive) cleared|=1u<<section;
  if (attack && stage_combat.attack_flash==7)
    engine_audio_command(CMD_PLAY_SFX,cham?CITY_SFX_WHIP:CITY_SFX_SWORD);
  if (hit || stage_combat.hp<old)
    engine_audio_command(CMD_PLAY_SFX,stage_combat.hp<old?CITY_SFX_HURT:CITY_SFX_HIT);
}

static void piece(u8 slot,u16 tile,s16 x,s16 y,u8 w,u8 h,u8 flip)
{
  if (x>=256 || x<=-32 || y>=224 || y<=-32) return;
  bios_sprlist[slot].pos_x=128+x;
  bios_sprlist[slot].pos_y=128+y;
  bios_sprlist[slot].width=w-1;
  bios_sprlist[slot].height=h-1;
  bios_sprlist[slot].tile=tile;
  bios_sprlist[slot].priority=1;
  bios_sprlist[slot].palette=2;
  bios_sprlist[slot].h_flip=flip;
  bios_sprlist[slot].v_flip=0;
}

static void draw(void)
{
  for (u8 slot=0;slot<22;++slot) {
    bios_sprlist[slot].pos_x=bios_sprlist[slot].pos_y=0;
    bios_sprlist[slot].next=slot==21?0:slot+1;
  }
  u8 flip=!stage_combat.facing;
  u8 visible=!stage_combat.game_over && !(stage_combat.invulnerable&4);
  s16 x=stage_player.x-camera_x+8,y=stage_player.y-32;
  if (cham) {
    u8 f=stage_combat.attack_flash?5:!stage_player.grounded?(stage_player.vy<0?3:4):
         walk_tick?1+((walk_tick>>3)&1):0;
    draw_actor(0,HERO+36*f,x-(f==5?(flip?32:16):24),y,48,48,3,flip,visible,21);
    if (f==5 && visible) {
      for (u8 i=0;i<2;++i) {
        piece(4+i,HERO+216+16*i,x+(flip?-64:32),y+32*i,4,i?2:4,flip);
        bios_sprlist[4+i].palette=3;
      }
    }
  } else {
    u8 f=phase2_pose(&stage_player,stage_combat.attack_flash,walk_tick);
    draw_actor(0,HERO+48*f,x-(flip?48:16),y+(stage_player.slide_timer?8:0),64,48,3,flip,visible,21);
  }
  StageEnemy *e=enemies;
  s16 ex=e->x+8-camera_x;
  if (room) {
    s16 left=boat-camera_x-36;
    u8 step=(boat>>4)&3;
    draw_actor(6,FERRYMAN+36*(step==3?1:step),left+4,126,48,48,2,1,1,21);
    for (u8 i=0;i<4;++i)
      piece(10+i,HULL+28*((boat>>4)&1)+8*i,left+i*32,160,i==3?2:4,2,0);
    if (!boarding && e->alive && age && !(e->hit_flash&1))
      draw_actor(14,pose<2?LEAP+48*pose:LEAP_TAIL+48*(pose-2),
                 ex-32,e->y-48,48,64,2,1,1,21);
  } else {
    draw_actor(6,FOE+48*pose,ex-24,e->y-48,48,64,2,!e->direction,
               e->alive && ex>=-24 && ex<280 && !(e->hit_flash&1),21);
  }
  u8 last=21;
  if (shot_dx) last=stage_items_sprite(last,shot_x-camera_x-4,shot_y-4,ITEM_SPARK,256);
  if (!boarding) {
    for (u8 i=0;i<3;++i)
      if (stage_combat.hp>8*i) last=stage_items_sprite(last,224+i*8,8,ITEM_HEAL,256);
    stage_items_draw(last,0,camera_x,0,256);
  }
  bios_copy_sprlist();
}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  load();
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(BIOS_VDP_DEFAULT_WINDOW>>10);
  stage_scroll();
  draw();
  engine_repeat_cdda(24);
  bios_load_pal_update((Palette *)(path_room+3));
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=CRAM_W;
  for (u8 i=0;i<64;++i) vdp_data_16=path_room[i+4];
  if (boarding) panel();
  while ((vdp_hvcounter_v&0xf8)!=0xe0) {}
  bios_vdp_disp_enable();
  passenger();
  for (;;) {
    bios_vblank_wait_default();
    u8 busy=boarding;
    input();
    if (stage_items_game_over()) return;
    if (!busy)
      stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                       !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    stage_scroll();
    draw();
    if (busy || !stage_player.grounded || stage_combat.game_over) continue;
    if (room?boat>=width-48:stage_player.x>=width-32) {
      u8 target=room?(cham?FILE_KEEP_CHAM_MMD:FILE_STAGE2C_MMD):FILE_LAKE_MMD;
      bios_vdp_disp_disable();
      engine_transition_scene(target,target,room?248:32,room?2480:128,&next_module);
      return;
    }
    if (bios_joy1_hit&PAD_START) {
      engine_save_position(cham?FILE_LAKE_CHAM_MMD:next_module,room?boat:stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
