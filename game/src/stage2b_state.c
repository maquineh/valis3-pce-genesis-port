/* STG2B: the forest approach and the crossing to the tower. */
#include "shared.h"
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 8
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
extern const u16 forest_hud[];
u32 stage1a_saved_stack_pointer;
enum { HUD_BASE=864, HUD_FIRST=182, HUD_COUNT=39, FOREST_Y=16 };
static u16 hud_state, forest_time, shown_time;
static u8 blade_half, forest_fraction, second_ticks, blade_ticks, shown_blade, swing;
extern const u16 forest_gauge[];
extern u8 forest_attack[];
enum { DIGITS=HUD_BASE+HUD_COUNT+2, BLADE=DIGITS+10, SWING_BASE=1000 };

/* TIME uses 60 PCE ticks per unit. Accumulate the PAL fraction without
 * slowing either the gauge or the four attack poses. */
static void forest_tick(void)
{
  u8 ticks=1;
#ifdef VALIS3_PAL
  if (++forest_fraction==5) { forest_fraction=0; ++ticks; }
#endif
  while (ticks--) {
    if (++second_ticks==60) { second_ticks=0; if (forest_time) --forest_time; }
    /* $CA77: speed adds half a charge unit per source tick. */
    if (blade_ticks<67) {
      ++blade_ticks;
      if (campaign_items.speed && !(blade_half^=1) && blade_ticks<67) ++blade_ticks;
    }
    if (swing) --swing;
  }
}
extern const u16 path_room[],lake_cham[];
extern u8 path_actors[],lake_actors[];
enum { HERO=256, FOE=688, FERRYMAN=688, HULL=796, LEAP=852, FONT=1000, LEAP_TAIL=1072 };
static u16 width,room,camera_x,last_a,last_b,boat;
static const u16 *front,*rear;
static const u8 *heights;
static u8 jump_hold,walk_tick,age,section,choice,cham,boarding,pose;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[STAGE_ENEMY_MAX];
#include "streamed_corridor.h"
#include "forest_actors.h"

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
  } else forest_reset();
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

/* The .mc2 window references tiles 182..220. The two half bars keep
 * odd health and mana values visible without rounding up. */
static void forest_window_load(void)
{
  const u16 *tiles=forest_hud+160;
  vdp_ctrl_32=to_vdp_addr(HUD_BASE*32)|VRAM_W;
  for (u16 i=0;i<HUD_COUNT*16;++i) vdp_data_16=tiles[i];
  for (u8 bar=0;bar<2;++bar) {
    const u16 *src=tiles+((bar?202:216)-HUD_FIRST)*16;
    for (u8 y=0;y<8;++y) {
      vdp_data_16=src[2*y];
      vdp_data_16=0;
    }
  }
  /* 905..932, followed by free space before pickups at 960. */
  for (u16 i=0;i<28*16;++i) vdp_data_16=forest_gauge[i];
  bios_dma_xfer_word_ram(to_vdp_addr(SWING_BASE*32),forest_attack,144*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_32=to_vdp_addr(ASCENT_WAVE_TILE*32)|VRAM_W;
  for (u16 i=0;i<sizeof(ascent_wave_tiles)/2;++i) vdp_data_16=ascent_wave_tiles[i];
  forest_time=400;
  forest_fraction=second_ticks=swing=0;
  blade_half=0;
  blade_ticks=67;
  shown_blade=255;
  shown_time=hud_state=0xffff;
  vdp_ctrl_16=VDP_REG_WIN_VPOS|5;
}

static void forest_window_draw(void)
{
  u16 state=(stage_combat.hp<<8)|(campaign_items.mana<<2)|campaign_items.power;
  u8 width=7+3*campaign_items.power;
  u8 charge=blade_ticks>4*width+3?4*width+3:blade_ticks;
  u8 refresh=state!=hud_state;
  if (!refresh && shown_time==forest_time && shown_blade==charge) return;
  hud_state=state;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  if (refresh) {
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
    for (u16 i=0;i<160;++i) {
      u16 tile=forest_hud[i];
      if (tile) tile+=HUD_BASE-HUD_FIRST;
      u8 col=i&31;
      if (i>=32 && i<96 && col>=4 && col<16) {
        u8 mp=i>=64;
        u8 units=mp?campaign_items.mana:stage_combat.hp;
        u8 used=2*(col-4);
        if (units<=used) tile=0;
        else if (units==used+1) tile=(tile&0x6000)|(HUD_BASE+HUD_COUNT+mp);
      }
      vdp_data_16=0x8000|tile;
    }
  }
  if (refresh || shown_time!=forest_time) {
    shown_time=forest_time;
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW+2*(3*32+27))|VRAM_W;
    vdp_data_16=0xe000|(DIGITS+forest_time/100);
    vdp_data_16=0xe000|(DIGITS+forest_time/10%10);
    vdp_data_16=0xe000|(DIGITS+forest_time%10);
  }
  if (refresh || shown_blade!=charge) {
    shown_blade=charge;
    /* PCE BAT $763..$76B and $773..$77B, four steps per cell
     * followed by three steps for the point of the sword. */
    for (u8 row=0;row<2;++row) {
      vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW+2*(101+32*row))|VRAM_W;
      for (u8 k=0;k<17;++k) {
        u8 part=k==width?5+(charge>4*k?charge-4*k:0):
                k<charge/4?0:k==charge/4?1+(charge&3):1;
        vdp_data_16=k>width?0x8000:0xc000|(BLADE+9*row+part);
      }
    }
  }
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
  bios_dma_xfer_word_ram(to_vdp_addr(FOE*32),lake_actors,
                         room?260*16:176*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  /* The waterfall leaves both vertical scroll words nonzero. */
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=0;
  vdp_data_16=0;
  if (!room) forest_window_load();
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
  waves[0].ticks=waves[1].ticks=0;
  reset();
  choice=cham=next_module==FILE_LAKE_CHAM_MMD;
  boarding=room;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16 || !support(stage_player.x+8)) reset();
    else {
      if (!room && forest_clock_valid(campaign_clock)) {
        u16 remaining=campaign_clock-FOREST_CLOCK_TAG;
        forest_time=(u16)(remaining+59)/60u;
        second_ticks=forest_time*60-remaining;
      }
      if (room && (stage_player.y==144 || cham)) {
        boarding=0;
        boat=stage_player.x;
      }
      stage_player.y=support(stage_player.x+8)-16;
      encounter(room?0:stage_player.x>>9);
    }
  }
  if (!room) campaign_clock=CLOCK_START;
  stage_items_begin(FILE_STAGE2B_MMD,&stage_combat.hp);
  stage_items_upload();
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
  forest_step();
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
    if (!stage_items_lose_life()) return;
    waves[0].ticks=waves[1].ticks=swing=0;
    reset();
    stage_combat.invulnerable=90;
  }
  if (!room) forest_tick();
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
  if (stage_player.x==previous+(room?2:0)) walk_tick=0;
  else if (++walk_tick>48) walk_tick=1;
  enemy_step();
  u8 attack=(bios_joy1_hit&(PAD_A|PAD_C))!=0;
  u8 old=stage_combat.hp;
  u8 hit;
  u8 fired=!room && attack && !stage_spell_input() && !stage_player.slide_timer &&
           stage_combat.attack_cooldown<=1;
  if (fired) {
    /* $489C compares against $2B even for the longer level 2/3 HUD. */
    u8 level=campaign_items.power-1, full=blade_ticks>=43;
    s8 dx=stage_combat.facing?2:-2;
    /* First free PCE slot, 9 before 8. Keep the older shot in place. */
    u8 j=waves[0].ticks!=0;
    u8 phase=waves[1].ticks ? waves[0].phase : 0;
    waves[j]=(AscentWave){stage_player.x+8+8*dx,stage_player.y-4,dx,
                          8+16*full+8*level,strength[2*level+full],phase};
    stage_combat.attack_cooldown=SWORD_COOLDOWN+1;
    stage_combat.attack_flash=8;
  }
  u8 wave_hit=!room && forest_wave_step();
  if (cham && !stage_spell_input()) {
    /* A constant tail can become a longword at an odd stack address on 68000. */
    volatile StageAttackStyle whip;
    whip.damage=campaign_items.power;
    whip.cooldown=16; whip.reach=62; whip.contact_damage=3;
    whip.sweep=0; whip.freeze=0;
    hit=stage_combat_step_tuned(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                                32,144,0,0,whip);
  } else hit=stage_items_attack(&stage_combat,enemies,attack && !fired,stage_player.x,stage_player.y,
                                32,144,0,stage_player.slide_timer!=0);
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                             &stage_player.slide_hit,campaign_items.power);
  if (fired) {
    blade_ticks=0;
    swing=23;
  }
  if (attack && stage_combat.attack_flash==7)
    engine_audio_command(CMD_PLAY_SFX,cham?CITY_SFX_WHIP:CITY_SFX_SWORD);
  if (wave_hit || hit || stage_combat.hp<old)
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
  s16 x=stage_player.x-camera_x+8,y=stage_player.y-32+(room?0:FOREST_Y);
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
    u16 tile=HERO+48*f;
    if (!room && swing && !stage_player.slide_timer)
      tile=swing>19?SWING_BASE:swing>15?HERO+48*3:
           swing>12?SWING_BASE+48:SWING_BASE+96;
    draw_actor(0,tile,x-(flip?48:16),y+(stage_player.slide_timer?8:0),64,48,3,flip,visible,21);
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
    for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
      ForestActor *a=&woodland[i];
      StageEnemy *actor=&enemies[i];
      if (!actor->alive || (actor->hit_flash&1)) continue;
      s16 left=actor->x-camera_x-8,feet=actor->y+16+FOREST_Y;
      u8 slot=6+2*i;
      if (a->kind==3) piece(slot,FOE+168+4*a->frame,left+8,feet-16,2,2,0);
      else if (a->kind==6) {
        u16 tile=FOE+48+24*a->frame;
        piece(slot,tile,left,feet-48,4,4,!actor->direction);
        piece(slot+1,tile+16,left,feet-16,4,2,!actor->direction);
      } else piece(slot,FOE+16*a->frame,left,feet-32,4,4,!actor->direction);
    }
  }
  u8 last=21;
  if (!boarding) {
    if (!room) forest_window_draw();
    else for (u8 i=0;i<3;++i)
      if (stage_combat.hp>8*i) last=stage_items_sprite(last,224+i*8,8,ITEM_HEAL,256);
    stage_items_draw(last,room,camera_x,room?0:FOREST_Y,256);
  }
  if (!room) {
    /* Keep every active sprite below the HUD mask, above the forest. */
    u8 slot=0;
    do {
      bios_sprlist[slot].priority=0;
      slot=bios_sprlist[slot].next;
    } while (slot);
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
      stage_items_tick(room,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                       !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    stage_scroll();
    draw();
    if (busy || !stage_player.grounded || stage_combat.game_over) continue;
    if (room?boat>=width-48:stage_player.x>=width-32) {
      u8 target=room?(cham?FILE_KEEP_CHAM_MMD:FILE_STAGE2C_MMD):FILE_LAKE_MMD;
      /* Finish the last forest scanout before blanking for the ferry. */
      if (!room) {
        while ((vdp_hvcounter_v&0xf8)!=0xe0) {}
      }
      bios_vdp_disp_disable();
      engine_transition_scene(target,target,room?248:32,room?2480:128,&next_module);
      return;
    }
    if (bios_joy1_hit&PAD_START) {
      if (!room)
        campaign_clock=FOREST_CLOCK_TAG+(forest_time?forest_time*60-second_ticks:0);
      engine_save_position(cham?FILE_LAKE_CHAM_MMD:next_module,room?boat:stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
