/* Valis III Mega CD - Stage 3A module (ice castle, captured Mednafen BAT/VRAM/CRAM).
 *
 * Source: states/stg3a_additional.mc4, a later STG3A gameplay capture.
 *   maps  : BAT row 32, columns 0-63, packed as two horizontal 32x24 screens
 *   tiles : 176 distinct BAT tile/palette pairs from the live VRAM
 *   actors: PCE frame descriptors and sprite palettes from the same capture
 *   packed by tools/pack_state_window.py and tools/pack_stage_actor_frames.py
 *
 * The Mega Drive plane A is only 64 cells wide, so the stage is streamed the
 * way the PC Engine original does it: the plane always holds the current
 * screen (columns 0-31) and the next screen (columns 32-63); when the player
 * has scrolled a full screen the pair is redrawn one screen further on.
 *
 * Note: the Mega CD links with -nostdlib, so avoid 32-bit division/modulo
 * (no __divsi3/__modsi3 in libgcc for this link).
 */

#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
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
extern u8 res_stage3a_state_tiles[];
extern u8 res_stage3a_state_pal[];
extern u8 res_stage3a_state_maps[];
extern u8 res_stage3a_actors[];
extern const u8 res_stage3a_patrol_steps[];

#define STAGE_SCREENS 2
#define STAGE_TILES 176
#define SCREEN_COLS 32
#define SCREEN_ROWS 24
#define PLAYER_TILE STAGE_TILES
#define ENEMY_TILE (PLAYER_TILE + 4 * 48)
#define HEART_TILE (ENEMY_TILE + 6 * 64)
#define HSCROLL_ADDR 0xBC00

static u8 screen_no;
static u16 camera_x;
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy stage_enemies[STAGE_ENEMY_MAX];
static u8 patrol_tick[STAGE_ENEMY_MAX];
static const StageSurface stage_surfaces[] = { {0,511,176,176} };
#define SPAWN_X 32
#define SPAWN_Y 160
#define SCENE_ID FILE_STAGE3A_MMD
#define STAGE_EXIT_X 496

static vdp_reg const stage_vdp_regs[] = {
    (VDP_REG_PL_SIZE & 0xFF00) | (VDP_PL_W64 | VDP_PL_H32),
    VDP_REG_MODE4,                    /* 240p, 32-cell screen */
    0};

/* Screen index s -> pointer to its 32x24 plane A entries (the packed array is
 * STAGE_SCREENS blocks of 32*24 words). */
static u8 const * screen_map(u8 s)
{
  if (s >= STAGE_SCREENS) s = STAGE_SCREENS - 1;
  u16 idx = (u16)s * (SCREEN_COLS * SCREEN_ROWS);
  return res_stage3a_state_maps + (idx << 1);
}
static u8 next_screen(u8 s)
{
  if (s + 1 >= STAGE_SCREENS) return STAGE_SCREENS - 1;
  return (u8)(s + 1);
}

static void draw_screen(u8 col, u8 s)
{
  bios_load_map(
    to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA
                + VDP_PLANE_POS(col, 0, Width64)) | VRAM_W,
    SCREEN_COLS - 1, SCREEN_ROWS - 1, screen_map(s));
}

static void stage_load(void)
{
  /* stage art + palette */
  bios_dma_xfer_word_ram(
    to_vdp_addr(vram_addr_from_tileidx(0)),
    &res_stage3a_state_tiles[0],
    (STAGE_TILES * 32) >> 1);
  bios_load_pal_update((Palette *)&res_stage3a_state_pal[0]);

  bios_dma_xfer_word_ram(
    to_vdp_addr(vram_addr_from_tileidx(PLAYER_TILE)),
    res_stage3a_actors,
    (HEART_TILE + 1 - PLAYER_TILE) * 16);

  /* plane A: clear, then draw the first two screens */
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
  stage_combat_init(&stage_combat, stage_enemies,
                    150,160,140,180, 400,160,390,430);
  patrol_tick[0] = patrol_tick[1] = 0;

  /* plane B stays clear behind the stage */
  bios_plane_fill(
    to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W,
    63, 31, 0);
}

static void stage_input(void)
{
  u8 previous_screen = screen_no;
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (!campaign_lose_life()) return;
    stage_player.x=SPAWN_X; stage_player.y=SPAWN_Y;
    stage_player.vy=0; stage_player.grounded=0;
    stage_player.slide_timer=0; stage_player.slide_hit=0;
    stage_combat_respawn(&stage_combat, stage_enemies, SPAWN_X, SPAWN_Y);
    stage_combat.hp = campaign_items.hp;
  }
  stage_combat_face(&stage_combat, bios_joy1_hold & PAD_LEFT,
                    bios_joy1_hold & PAD_RIGHT);
  if (!stage_player.slide_timer && (bios_joy1_hold & PAD_DOWN) &&
      (bios_joy1_hit & PAD_B) && stage_player.grounded) {
    stage_slide_start(&stage_player, stage_combat.facing);
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_JUMP);
  }
  stage_physics_step(&stage_player, stage_surfaces,
                     sizeof(stage_surfaces) / sizeof(stage_surfaces[0]),
                     0, 0,
                     STAGE_SCREENS * 256, bios_joy1_hold & PAD_LEFT,
                     bios_joy1_hold & PAD_RIGHT, bios_joy1_hit & PAD_B,
                     SPAWN_X, SPAWN_Y);
  stage_items_attack(&stage_combat, stage_enemies,
                    (bios_joy1_hit & (PAD_A | PAD_C)) != 0 && !stage_player.slide_timer,
                    stage_player.x, stage_player.y, SPAWN_X, SPAWN_Y,
                    1, stage_player.slide_timer != 0);
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat, stage_enemies,
                              stage_player.x, stage_player.y,
                              &stage_player.slide_hit, campaign_items.power);
  camera_x = stage_player.x > 120 ? stage_player.x - 120 : 0;
  if (camera_x > (STAGE_SCREENS - 1) * 256)
    camera_x = (STAGE_SCREENS - 1) * 256;
  screen_no = camera_x >> 8;
  if (screen_no != previous_screen) {
    draw_screen(0, screen_no);
    draw_screen(SCREEN_COLS, next_screen(screen_no));
  }
}

static void player_draw(u16 previous_x)
{
  u8 flip = !stage_combat.facing;
  u8 pose = previous_x == stage_player.x ? 0 : 1 + ((stage_player.x >> 4) & 1);
  if (stage_combat.attack_flash || stage_player.slide_timer) pose = 3;
  draw_actor(0, PLAYER_TILE + pose * 48,
             (s16)stage_player.x - camera_x - (flip ? 40 : 8),
             (s16)stage_player.y - (stage_player.slide_timer ? 24 : 32),
             64, 48, 3, flip, !stage_combat.game_over && !(stage_combat.invulnerable & 4), 14);
  for (u8 i = 0; i < STAGE_ENEMY_MAX; ++i) {
    StageEnemy *enemy = &stage_enemies[i];
    s16 x = enemy->x - (s16)camera_x - 24;
    u8 in_view = enemy->alive && x > -64 && x < 256;
    u8 tick = patrol_tick[i], hold = res_stage3a_patrol_steps[0];
    /* The source holds its final pose. The port restarts the sequence when
     * the actor enters view, or turns around after reaching that pose. */
    if (!in_view || (tick == hold && (enemy->x == enemy->left || enemy->x == enemy->right)))
      tick = 0;
    u8 frame = res_stage3a_patrol_steps[1 + tick];
    draw_actor(4 + i * 4, ENEMY_TILE + frame * 64, x, enemy->y - 48,
               64, 64, 2, !enemy->direction, in_view && !(enemy->hit_flash & 1), 14);
    patrol_tick[i] = in_view && tick < hold ? tick + 1 : tick;
  }
  for (u8 i = 0; i < 3; ++i) {
    u8 slot = 12 + i;
    bios_sprlist[slot].pos_x = 128 + 224 + i * 8;
    bios_sprlist[slot].pos_y = i * 8 < stage_combat.hp ? 136 : 0;
    bios_sprlist[slot].tile = HEART_TILE;
    bios_sprlist[slot].width = bios_sprlist[slot].height = 0;
    bios_sprlist[slot].h_flip = bios_sprlist[slot].v_flip = 0;
    bios_sprlist[slot].palette = 2;
    bios_sprlist[slot].priority = 1;
    bios_sprlist[slot].next = i < 2 ? slot + 1 : 0;
  }
  stage_items_draw(14, 0, camera_x, 0, 256);
  bios_copy_sprlist();
}

static void stage_scroll(void)
{
  u16 hscroll[2];
  hscroll[0] = -(camera_x & 255);
  hscroll[1] = hscroll[0];
  bios_dma_xfer(to_vdp_addr(HSCROLL_ADDR), (const u8 *)hscroll, 2);
}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  stage_load();
  stage_items_begin(SCENE_ID, &stage_combat.hp);
  stage_items_upload();
  bios_vdp_disp_enable();
  camera_x = stage_player.x > 120 ? stage_player.x - 120 : 0;
  if (camera_x > (STAGE_SCREENS - 1) * 256) camera_x = (STAGE_SCREENS - 1) * 256;
  screen_no = camera_x >> 8;
  draw_screen(0, screen_no);
  draw_screen(SCREEN_COLS, next_screen(screen_no));

  for (;;)
  {
    bios_vblank_wait_default();
    u16 previous_x = stage_player.x;
    stage_input();
    if (stage_items_game_over()) return;
    stage_items_tick(0, stage_player.x + 8, stage_player.y + 16, &stage_combat.hp,
                       !stage_combat.game_over, stage_combat.facing,
                       stage_combat.attack_flash && !stage_spell_input());
    player_draw(previous_x);
    stage_scroll();

    if (stage_combat_exit_ready(stage_enemies, stage_player.x, STAGE_EXIT_X)) {
      engine_transition_scene(FILE_STAGE2_MMD, FILE_STAGE2_MMD, 32, 160,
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
