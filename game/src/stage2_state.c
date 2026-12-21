/* STG2A opening assembled from its PCE raster split, VRAM and actor frames. */

#include "shared.h"
#include "stage_physics.h"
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

extern u8 next_module;
extern u8 res_stage2_state_tiles[];
extern u8 res_stage2_state_pal[];
extern u8 res_stage2_state_maps[];
extern const u8 res_stage2_floor[];
extern u8 res_stage2_actors[];
extern u16 res_stage2_hud[];

#define STAGE_SCREENS 4
#define STAGE_TILES 153
#define COAST_WINDOW 0xF000
extern u8 res_stage2_sea[];
#define SCREEN_COLS 32
#define SCREEN_ROWS 28
#define PLAYER_TILE STAGE_TILES
#define PLAYER_FRAME_TILES 48
#define ENEMY_TILE (PLAYER_TILE + PHASE2_PLAYER_FRAMES * PLAYER_FRAME_TILES)

static u8 screen_no, walk_tick, displayed_hp;
static u16 camera_x;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];
#define SPAWN_X 32
#define SPAWN_Y 160
#define SCENE_ID FILE_STAGE2_MMD
#define STAGE_EXIT_X 992

/* The map packer emits the contact line at each world pixel. Both actors
 * have 16px collision boxes, centred eight pixels right of their origin. */
static u16 coast_ground_y(u16 x)
{
  return res_stage2_floor[x + 8] - 16;
}

static void coast_land(u8 follow_ground)
{
  u16 y = coast_ground_y(stage_player.x);
  if (y == 255 - 16) return;
  if (follow_ground || stage_player.y >= y) {
    stage_player.y = y;
    stage_player.grounded = 1;
    stage_player.vy = 0;
  }
}

#include "coast_ascent.h"

static vdp_reg const stage_vdp_regs[] = {
    (VDP_REG_PL_SIZE & 0xFF00) | (VDP_PL_W64 | VDP_PL_H32),
    VDP_REG_MODE4,                    /* 224p, 32-cell screen */
    0};

/* Each screen contains 32 by 28 plane A entries. */
static u8 const * screen_map(u8 s)
{
  if (s >= STAGE_SCREENS) s = STAGE_SCREENS - 1;
  u16 idx = (u16)s * (SCREEN_COLS * SCREEN_ROWS);
  return res_stage2_state_maps + (idx << 1);
}

static void draw_screen(u8 s)
{
  u16 col = (s & 1) * SCREEN_COLS;
  bios_load_map(
    to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA
                + VDP_PLANE_POS(col, 0, Width64)) | VRAM_W,
    SCREEN_COLS - 1, SCREEN_ROWS - 1, screen_map(s));
}

/* Alternate the two halves of plane A. Replacing the visible half at
 * x = 256/512 showed the next slope for one frame under stationary feet. */
static u8 previous_screen;
static void update_camera(u8 initial)
{
  previous_screen = screen_no;
  camera_x = stage_player.x > 120 ? stage_player.x - 120 : 0;
  if (camera_x > (STAGE_SCREENS - 1) * 256)
    camera_x = (STAGE_SCREENS - 1) * 256;
  screen_no = camera_x >> 8;
  if (initial) previous_screen = STAGE_SCREENS + 1;
}

/* Submit scroll and sprites before a long map transfer can overrun VBlank. */
static void stream_camera(void)
{
  if (screen_no < previous_screen) draw_screen(screen_no);
  if (screen_no + 1 < STAGE_SCREENS &&
      (screen_no > previous_screen || previous_screen > screen_no + 1))
    draw_screen(screen_no + 1);
  previous_screen = screen_no;
}

static void stage_load(void)
{
  /* stage art + palette */
  bios_dma_xfer_word_ram(
    to_vdp_addr(vram_addr_from_tileidx(0)),
    &res_stage2_state_tiles[0],
    (STAGE_TILES * 32) >> 1);

  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(PLAYER_TILE)),
                         res_stage2_actors, (PHASE2_PLAYER_FRAMES * PLAYER_FRAME_TILES + 48) * 16);
  /* The first pose precedes the dialogue tiles. Other poses are above items. */
  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(ASCENT_TILE)),
      res_stage2_actors + (PHASE2_PLAYER_FRAMES * PLAYER_FRAME_TILES + 48)*32,
      416*16);
  walk_tick = 0;
  displayed_hp = 255;

  /* Populate the camera window after resolving CONTINUE. */
  bios_plane_fill(
    to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA) | VRAM_W,
    63, 31, 0);
  screen_no = 0;
  camera_x = 0;
  stage_player.x = SPAWN_X;
  stage_player.y = SPAWN_Y;
  stage_player.vy = 0;
  stage_player.grounded = 0;
  engine_resume_position(SCENE_ID, &stage_player.x, &stage_player.y);
  /* A torn or stale CONTINUE coordinate must not place the player outside this capture. */
  if (stage_player.x > STAGE_SCREENS * 256 - 16 || stage_player.y > 176) {
    stage_player.x = SPAWN_X; stage_player.y = SPAWN_Y;
    stage_player.vy = 0; stage_player.grounded = 0;
  }
  if (res_stage2_floor[stage_player.x+8] == 255) {
    while (stage_player.x && res_stage2_floor[stage_player.x+8] == 255)
      --stage_player.x;
    stage_player.x -= 12;
    stage_player.y = coast_ground_y(stage_player.x);
  }
  /* A legacy save may still be on the old flat floor inside the cliff. */
  coast_land(0);
  stage_combat_init(&stage_combat, stage_enemies,
                    140,160,100,170, 210,160,180,235);
  ascent_reset();

  /* Fill both halves once. Plane A streams only the solid cliffs. */
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),
                         res_stage2_sea, 64 * 28);
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(COAST_WINDOW>>10);
  vdp_ctrl_16=VDP_REG_WIN_HPOS;
  vdp_ctrl_16=VDP_REG_WIN_VPOS|5;
}

#include "phase2_actor.h"
#include "coast_meeting.h"

static void stage_input(void)
{
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!campaign_lose_life()) return;
    stage_player.x=SPAWN_X; stage_player.y=SPAWN_Y;
    stage_player.vy=0; stage_player.grounded=0;
    stage_player.slide_timer=0; stage_player.slide_hit=0;
    stage_combat_respawn(&stage_combat, stage_enemies, SPAWN_X, SPAWN_Y);
    stage_combat.hp = campaign_items.hp;
    ascent_reset();
  }
  /* Below the lip the fall is committed. Keep the common physics
   * helper from silently resetting the player at y=176. */
  if (stage_player.y > SPAWN_Y && res_stage2_floor[stage_player.x+8] == 255) {
    if (stage_player.vy < 24) stage_player.vy += 2;
    stage_player.y += stage_player.vy / 4;
    if (stage_player.y >= 256) {
      stage_combat.hp = 0;
      stage_combat_set_dead(&stage_combat, 1);
    }
    return;
  }
  u8 attack = (bios_joy1_hit & (PAD_A | PAD_C)) != 0;
  u8 old_hp = stage_combat.hp;
  stage_combat_face(&stage_combat, bios_joy1_hold & PAD_LEFT,
                    bios_joy1_hold & PAD_RIGHT);
  u16 previous_x = stage_player.x;
  u8 slide_started = 0;
  if (!stage_player.slide_timer && (bios_joy1_hold & PAD_DOWN) &&
      (bios_joy1_hit & PAD_B) && stage_player.grounded) {
    stage_slide_start(&stage_player, stage_combat.facing);
    slide_started = 1;
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_JUMP);
  }
  u8 jumped = !slide_started && (bios_joy1_hit & PAD_B) && stage_player.grounded;
  /* Use common movement and gravity, then sample the new foot position.
   * A grounded slide follows the slope in either direction. */
  u8 follow_ground = stage_player.grounded && !jumped;
  phase2_jump(&stage_player, jumped, bios_joy1_hold & PAD_B);
  stage_physics_step(&stage_player, 0, 0, 0, 0,
                     STAGE_SCREENS * 256, bios_joy1_hold & PAD_LEFT,
                     bios_joy1_hold & PAD_RIGHT, bios_joy1_hit & PAD_B,
                     SPAWN_X, SPAWN_Y);
  /* A low jump cannot snap up the vertical face on either side. */
  if (res_stage2_floor[previous_x+8] == 255 &&
      res_stage2_floor[stage_player.x+8] != 255 &&
      stage_player.y > coast_ground_y(stage_player.x))
    stage_player.x = previous_x;
  coast_land(follow_ground);
  if (jumped) engine_audio_command(CMD_PLAY_SFX, CITY_SFX_JUMP);
  if (guard_waiting) {
    if (stage_player.x > 120) stage_player.x = 120;
    if (stage_player.x == previous_x || !stage_player.grounded) walk_tick = 0;
    else if (++walk_tick > 48) walk_tick = 1;
    return;
  }
  ascent_step();
  if (!stage_player.grounded || stage_player.slide_timer || stage_player.x == previous_x)
    walk_tick = 0;
  else if (++walk_tick > 48) walk_tick = 1;
  u8 hit = stage_items_attack(&stage_combat, stage_enemies,
                             attack && !stage_player.slide_timer,
                             stage_player.x, stage_player.y, SPAWN_X, SPAWN_Y,
                             0, stage_player.slide_timer != 0);
  if (stage_player.slide_timer && stage_combat_slide_power(
        &stage_combat, stage_enemies, stage_player.x, stage_player.y,
        &stage_player.slide_hit, campaign_items.power)) hit = 1;
  ascent_hit();
  if (attack && !stage_player.slide_timer)
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_SWORD);
  if (hit || stage_combat.hp < old_hp)
    engine_audio_command(CMD_PLAY_SFX, stage_combat.hp < old_hp ? CITY_SFX_HURT : CITY_SFX_HIT);
  update_camera(0);
}

static void player_draw(void)
{
  /* Track high jumps without crossing the fixed 40px window. */
  u16 lift = stage_player.y < 76 ? 76-stage_player.y : 0;
  u8 frame = phase2_pose(&stage_player, stage_combat.attack_flash, walk_tick);
  u8 flip = !stage_combat.facing;
  draw_actor(0, PLAYER_TILE + frame * PLAYER_FRAME_TILES,
             (s16)stage_player.x - camera_x - (flip ? 40 : 8),
             (s16)stage_player.y - 32 + lift,
             64, 48, 3, flip, !stage_combat.game_over && !(stage_combat.invulnerable & 4), 11);
  if (guard_waiting) {
    guard_draw(0);
  } else {
    static const u16 poses[] = {ENEMY_TILE, ASCENT_TILE, ASCENT_TILE+48,
      ASCENT_TILE+96, ASCENT_TILE+144, ASCENT_TILE+192, ASCENT_TILE+256};
    StageEnemy *s = stage_enemies;
    StageEnemy *f = s+1;
    u8 pose = flash_age[0] ? 0 : scorpion_pose;
    u8 width = pose >= 5 ? 64 : 48;
    s16 origin = pose == 6 ? 16 : 24;
    s16 x = s->x + 8 - camera_x - (s->direction ? origin : width-origin);
    if (pose == 6) x += s->direction ? 8 : -8;
    draw_actor(4, flash_age[0] ? ASCENT_TILE+352 : poses[pose],
               x, s->y-48+lift, width,64,2,!s->direction,
               (s->alive || flash_age[0]) && x > -width && x < 256,8);
    x = f->x - camera_x - 8;
    /* Keep SAT writes word-aligned on the 68000. Combining bitfields
     * into a long at byte 3 otherwise raises an address error. */
    volatile u16 *sat = (volatile u16 *)&bios_sprlist[8];
    sat[0] = (f->alive || flash_age[1]) && x > -32 && x < 256 ? 128+f->y-8+lift : 0;
    sat[1] = 0x0f00;
    sat[2] = 0xc000 | (ASCENT_TILE+(flash_age[1] ? 400 : 320+((wing_tick>>3)&1)*16));
    sat[3] = (128+x) & 511;
    stage_items_draw(8, 0, camera_x, lift, 256);
  }
  coast_scroll(lift);
  bios_copy_sprlist();
  if (displayed_hp != stage_combat.hp) {
    static u16 hud[32 * 5];
    for (u16 i = 0; i < 32 * 5; ++i) hud[i] = res_stage2_hud[i];
    for (u8 i = (stage_combat.hp + 1) / 2; i < 12; ++i) hud[32 + 4 + i] = res_stage2_hud[0];
    /* H32 window stride is 32 cells, unlike the 64-cell field. */
    vdp_ctrl_32=to_vdp_addr(COAST_WINDOW)|VRAM_W;
    for (u16 i=0;i<160;i++) vdp_data_16=hud[i]|0x8000;
    displayed_hp = stage_combat.hp;
  }
}

static void guard_dialogue(void)
{
#ifdef VALIS3_PAL
  const u16 hz = 50;
#else
  const u16 hz = 60;
#endif
  static const u8 seconds[] = {6, 5, 6, 5};
  walk_tick = stage_player.slide_timer = 0;
  stage_combat.facing = 1;
  player_draw();
  /* Extend the rear cliff behind the ledge during the stationary close-up.
   * Reuse solid rock rows, keeping the grass and both feet in front. */
  const u16 *cliff = (const u16 *)screen_map(0);
  for (u8 row=16; row<22; ++row) {
    vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA + row*128 + 26) | VRAM_W;
    for (u8 col=13; col<32; ++col)
      vdp_data_16 = cliff[(25 + row%3)*32 + (col & 15)];
  }
  for (u8 page=0; page<4; ++page) {
    for (u16 tick=0; tick<hz*seconds[page]; ++tick) {
      bios_vblank_wait_default();
      if (bios_joy1_hit & PAD_START) goto finished;
      if (tick == 0) guard_page(page);
      guard_draw(page == 3);
      bios_copy_sprlist();
      if (tick > 8 && (bios_joy1_hit & (PAD_A|PAD_B|PAD_C))) break;
    }
  }
finished:
  guard_waiting = 0;
  bios_vblank_wait_default();
  draw_screen(0);
  bios_load_pal_update((Palette *)res_stage2_state_pal);

}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  stage_load();
  guard_begin();
  stage_items_begin(SCENE_ID, &stage_combat.hp);
  stage_items_upload();
  update_camera(1);
  player_draw();
  stream_camera();
  engine_repeat_cdda(24); /* Coast, original PCE track 40. */
  /* Keep the old palette and any partially uploaded tiles off screen. */
  phase2_reveal(guard_waiting ? (Palette *)intro_palette : (Palette *)res_stage2_state_pal);

  for (;;)
  {
    bios_vblank_wait_default();
    stage_input();
    if (stage_items_game_over()) return;
    if (guard_waiting && stage_player.x == 120 && stage_player.grounded)
      guard_dialogue();
    if (!guard_waiting) stage_items_tick(0, stage_player.x + 8, stage_player.y + 16, &stage_combat.hp,
                       !stage_combat.game_over, stage_combat.facing,
                       stage_combat.attack_flash && !stage_spell_input());
    player_draw();
    stream_camera();

    if (stage_player.x >= STAGE_EXIT_X && stage_player.grounded && !stage_combat.game_over) {
      /* Fade all four banks together before handing Word RAM back. */
      const u16 *cram=(const u16 *)(res_stage2_state_pal+2);
      for (s16 level=6;level>=0;--level) {
        bios_vblank_wait_default();
        vdp_ctrl_16=VDP_REG_AUTOINC|2;
        vdp_ctrl_32=CRAM_W;
        for (u8 i=0;i<64;++i) {
          u16 c=cram[i];
          u16 r=(c>>1)&7, g=(c>>5)&7, b=(c>>9)&7;
          vdp_data_16=((r>level?level:r)<<1)|((g>level?level:g)<<5)|((b>level?level:b)<<9);
        }
      }
      bios_vdp_disp_disable();
      engine_transition_scene(FILE_STAGE2A2_MMD, FILE_STAGE2A2_MMD, 80, 172,
                              &next_module);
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
