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
#include "compact_heart.h"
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
static SkullMotion skull_motion;
static ColumnShot column_shots[STG4A_SHOTS];
static Stage4aSword swords[STG4A_SWORDS];

StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];
static u16 width, sector, room, last_a, last_b, zone_base;
static const u16 *front,*rear;
static const u8 *heights;
static u8 jump_hold;
#define SPAWN_X 32
#define SCENE_ID next_module

static u8 ice_active;
#include "streamed_corridor.h"

#include "cemetery.h"
#include "boss_flash.h"
#ifdef STG4B_GUARDIAN_ROOM
/* Keep the shared module RAM addresses used by the campaign monitor. */
static struct { u8 pending,bank; } guard_palette;
#else
static u8 ashura_bank;
#endif
/* The cemetery bank ends at 953. Keep the player heart at 688. */
#define BOSS_HEART (STAGE_ITEM_TILE-1)
#include "iceboss.h"
#include "sandguard.h"

#ifdef STG4B_GUARDIAN_ROOM
__attribute__((noinline,cold))
static void reset_sand(void)
{
  for (u8 i=0;i<10;++i) sand[i].vx=0;
}
#endif

static void reset(void)
{
  if (ice_active) {
#if defined(VALIS3_PAL) && defined(STG4B_GUARDIAN_ROOM)
    /* The BIOS poll can leave the PAL retry a few clocks early.
     * Sample H before blanking and spend eight extra clocks on the
     * early path. Keep the branch short and the CRAM writes later. */
    asm volatile("cmpi.b #39,0xc00009\n\tbhi.s 1f\n\texg %%d0,%%d0\n\tnop\n1:"
                 ::: "cc","memory");
#endif
    bios_vdp_disp_disable();
    cemetery_load();
#if !defined(VALIS3_PAL) || !defined(STG4B_GUARDIAN_ROOM)
    bios_vdp_disp_enable();
#endif
#ifdef STG4B_GUARDIAN_ROOM
    /* End the frozen SAT at slot zero. In PAL the VDP can fetch the
     * sprites for line 40 as soon as the display is enabled. */
    vdp_ctrl_32=to_vdp_addr(0xb802)|VRAM_W;
    vdp_data_16=0;
#ifdef VALIS3_PAL
    /* The SAT is clear. Retain the original display edge at x34. */
    asm volatile("nop\n\tnop" ::: "memory");
    bios_vdp_disp_enable();
#endif
    guard_restore_sky();
  } else {
    /* guard_begin already retired all desert projectiles on lock. */
    reset_sand();
#endif
  }
  ice_active=0;
  boss_color_ticks=0;
  cave_seed=0x7a16;
#ifndef STG4B_GUARDIAN_ROOM
  for (u8 i=0;i<10;++i) sand[i].vx=0;
#endif
  stage_player=(StagePhysics){SPAWN_X,support(SPAWN_X+8)-16,0,1,0,0,0};
  stage_combat_init(&stage_combat,stage_enemies,0,0,0,240,0,0,0,240);
  /* Close unclaimed drops on retry without clearing collected flags. */
  stage_items_begin(sector==544?FILE_STAGE4A_MMD:sector==584?FILE_STAGE4B_MMD:FILE_STAGE4C_MMD,
                    &stage_combat.hp);
  jump_hold=anim_tick=player_moving=0;
  last_a=last_b=999;
  for (u8 i=0;i<STG4A_SHOTS;++i) column_shots[i].active=0;
  for (u8 i=0;i<STG4A_SWORDS;++i) swords[i].life=0;
  zone_base=0;
  cemetery_reset();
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
  load_compact_heart(PLAYER_TILE+48);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
#if defined(VALIS3_PAL) && defined(STG4B_GUARDIAN_ROOM)
  /* This room's table survives a retry. Read its count only on entry. */
  site_count=((const u16 *)(heights+192))[1];
#endif
  cemetery_load();
  if (room==2 && (sector==584 || sector==624)) {
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    vdp_ctrl_32=to_vdp_addr(BOSS_HEART*32)|VRAM_W;
    vdp_data_32=0x00ff0ff0;
    vdp_data_32=0x0fddfddf;
    vdp_data_32=0xfddfdddf;
    vdp_data_32=0xfccccccf;
    vdp_data_32=0x0f8888f0;
    vdp_data_32=0x00f88f00;
    vdp_data_32=0x000ff000;
    vdp_data_32=0;
  }
#ifndef STG4B_GUARDIAN_ROOM
  if (sector==624 && room==2) {
    ice_art=(const u8 *)(sites+site_count);
    ice_font();
  }
#endif
  reset();
  if (engine_resume_position(SCENE_ID,&stage_player.x,&stage_player.y)) {
    if (stage_player.x>width-16 || !support(stage_player.x+8)) reset();
    else {
      stage_player.y=support(stage_player.x+8)-16;
    }
  }
  fourth_index=sector==544?0:sector==584?1:2;
  /* The single-height collision map closes recesses under six ledges.
   * Preserve their lower route and the source inventory indices. */
  for (u8 i=0;i<STAGE_PICKUP_COUNT;++i) {
    StagePickup *star=&room_stars[i];
    *star=fourth_stars[fourth_index][i];
    if (!star->boxed || star->room!=room) continue;
    u16 floor=heights[star->x>>3];
    if (floor && floor<=star->y) {
      if (star->x+24<width && heights[(star->x+24)>>3]>=star->y+8)
        star->x+=24;
      else
        star->y=floor-8; /* Shelf above the ice gap. */
    }
  }

}

static void stage_input(void)
{
  u16 previous_x=stage_player.x;
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) {
#ifdef STG4B_GUARDIAN_ROOM
      --stage_combat.death_timer;
#else
      if (!--stage_combat.death_timer && ice_active==2) guard_restore_sky();
#endif
      return;
    }
    if (!campaign_lose_life()) return;
    reset();
    stage_combat.invulnerable=90;
  }
  stage_combat_face(&stage_combat,bios_joy1_hold&PAD_LEFT,bios_joy1_hold&PAD_RIGHT);
  move();
  if (sector==584 && room==2 && !ice_active && stage_player.x>=width-136)
    guard_begin();
  if (sector==624 && room==2 && !ice_active && stage_player.x>=width-136)
    ice_begin();
  if (ice_active && stage_player.x<width-256) stage_player.x=width-256;
  if (sector==544) cemetery_step();
  else if (sector==584) { if (!ice_active) desert_step(); }
  else if (!ice_active) cave_step();
  u16 local_x=stage_player.x-zone_base;

  player_moving = stage_player.x != previous_x;
  if (player_moving) ++anim_tick;
  {
    if (ice_active==2) guard_step();
    else if (ice_active) ice_step(local_x);
    u8 attack = (bios_joy1_hit & (PAD_A | PAD_C)) != 0;
    u8 damage = 3 + campaign_items.power;
    u8 magic = 0;
    if (attack && stage_spell_input()) {
      for (u8 i = 0; stage_combat.attack_cooldown <= 1 && i < STG4A_SWORDS; ++i)
        if (!swords[i].life) { magic = stage_items_cast(stage_player.x + 8, stage_player.y); break; }
      attack = magic != 0;
      if (magic == ITEM_FIRE || magic == ITEM_THUNDER) damage += 2;
    }
    u8 old_hp=stage_enemies[1].hp;
    stg4a_combat_step_tuned(&stage_combat, stage_enemies, &skull_motion, column_shots,
                            swords, local_x, stage_player.y, attack, 0,
                            damage, campaign_items.speed ? 7 : 10, magic == ITEM_ICE, ice_active==2?22:sector==544||ice_active?40:24,
                            ice_active==2?ice_art[-1]:3);
#ifdef STG4B_GUARDIAN_ROOM
    if (ice_active==2 && stage_enemies[1].hp && stage_enemies[1].hp<old_hp)
      boss_color_ticks=GUARD_RED_FRAMES+2;
#else
    if (ice_active==1 && stage_enemies[1].hp && stage_enemies[1].hp<old_hp)
      boss_color_hit();
#endif
  }
  if (!ice_active) cemetery_hits();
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

static u8 cemetery_draw(u8 last)
{
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    u8 f=a->frame;
    if (!a->kind || !f || (a->flash&1)) continue;
    s16 x=a->x-camera_x,y=a->y;
    if (sector==544 && (f==51 || f==52)) {
      piece(++last,x-16,y-32,SKULL_ANIM_TILE+16*(f-51),4,4,a->flip);
    } else if (sector==544 && (f==45 || f==46)) {
      for (u8 j=0;j<3;++j)
        piece(++last,x-16,y-80+32*j,COLUMN_ANIM_TILE+40*(f-45)+16*j,4,j==2?2:4,0);
    } else {
      u8 index=sector!=544 || f<=44?f-41:f<=49?f-43:f-48;
      const GravePiece *p=parts+8*index;
      for (u8 j=0;j<8 && p->tile && last<53;++j,++p) {
        s16 left=x+(a->flip?-p->x-8*p->w:p->x);
        if (left>=256 || left<=-32 || y+p->y>=224 || y+p->y<=-32) continue;
        piece(++last,left,y+p->y,p->tile,p->w,p->h,a->flip);
      }
    }
    if (last>=53) break;
  }
  for (u8 i=15;i<last;++i) bios_sprlist[i].next=i+1;
  bios_sprlist[last].next=0;
  return last;
}

static void player_draw(void)
{
  u8 i;
  u16 player_frame = PLAYER_TILE;
  if (stage_combat.attack_flash) player_frame = ANIM_TILE + 48;
  else if (player_moving) player_frame = ANIM_TILE + ((anim_tick & 8) ? 24 : 0);
  /* The collision body stays 16x16; place the 32x48 art around its feet. */
  for (i=0; i<(56); ++i) {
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
  if (sector!=544 && !ice_active) {
    const GravePiece *orb=parts+8*((sector==584?49:63)-41);
    for (i=0;i<10;++i) if (sand[i].vx)
      piece(i<4?2+i:6+i,(s16)(sand[i].x-zone_base*16)/16+orb->x,
            sand[i].y/16+orb->y,orb->tile,orb->w,orb->h,0);
  } else if (sector==544) {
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
  if (!ice_active) last=cemetery_draw(last);
  for (i=0;i<STG4A_SWORDS;++i)
    if (swords[i].life)
      last=stage_items_sprite(last,swords[i].x/16+zone_base-camera_x-4,swords[i].y/16-4,ITEM_SPARK,256);
  if (ice_active==2) last=guard_draw(last);
  else if (ice_active) last=ice_draw(last);
  stage_items_draw(last, room, camera_x, 0, 256);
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
#ifdef STG4B_GUARDIAN_ROOM
    if (guard_palette.pending) guard_colors();
#else
    if (ashura_bank || ice_active==1) {
      u8 bank = ice_active==1 ? (boss_color_step()?2:1) : 0;
      if (bank!=ashura_bank) {
        boss_set_colors(64,bank==2?ashura_damage:bank?ashura_normal:phase4_room+36);
        ashura_bank=bank;
      }
    }
#endif
    if (ice_active==1 && ice_clear>=48) {
      if (!ice_delay || (bios_joy1_hit&(PAD_A|PAD_C|PAD_START))) {
        if (ice_page==6) {
          bios_vdp_disp_disable();
          engine_transition_scene(FILE_TOWER_MMD,FILE_ACT4,32,2496,&next_module);
          return;
        }
        ice_dialog();
        player_draw();
      }
      --ice_delay;
      continue;
    }
    stage_input();
    if (stage_items_game_over()) return;
    stage_items_tick(room, stage_player.x + 8, stage_player.y + 16, &stage_combat.hp,
                     !stage_combat.game_over, stage_combat.facing, stage_combat.attack_flash);
#ifdef STG4B_GUARDIAN_ROOM
    /* Allow the damage flash to finish before holding the final
     * list in VRAM. Keep it until reset cuts
     * the link, without queuing another copy for the reload blank. */
    if (stage_combat.game_over && ice_active==2 && stage_combat.death_timer<32) continue;
#endif
    stage_scroll();
    player_draw();

    if (stage_combat.game_over || !stage_player.grounded) continue;
    if ((!ice_active || (ice_active==2 && guard_clear>=48)) && stage_player.x>=width-32) {
      static const u8 next[]={FILE_STAGE4A2_MMD,FILE_STAGE4B_MMD,FILE_STAGE4B2_MMD,
        FILE_STAGE4B3_MMD,FILE_STAGE4C_MMD,FILE_STAGE4C2_MMD,FILE_STAGE4C3_MMD};
      u8 target=next[room+(sector==544?0:sector==584?2:5)];
#if defined(STG4B_GUARDIAN_ROOM) && !defined(VALIS3_PAL)
      /* Match the last sky pixel of the old post-defeat SAT path. */
      asm volatile(".rept 35\n\tnop\n\t.endr" ::: "memory");
#endif
      bios_vdp_disp_disable();
      engine_transition_scene(target,target,32,128,&next_module);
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
