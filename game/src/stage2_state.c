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
#define STAGE_TILES 168
#define SCREEN_COLS 32
#define SCREEN_ROWS 28
#define PLAYER_TILE STAGE_TILES
#define PLAYER_FRAME_TILES 48
#define ENEMY_TILE (PLAYER_TILE + PHASE2_PLAYER_FRAMES * PLAYER_FRAME_TILES)

static u8 screen_no, walk_tick, encounter_started, displayed_hp, room_no;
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
  if (follow_ground || stage_player.y >= y) {
    stage_player.y = y;
    stage_player.grounded = 1;
    stage_player.vy = 0;
  }
}

static void place_patrol(void)
{
  for (u8 i = 0; i < STAGE_ENEMY_MAX; ++i)
    stage_enemies[i].y = coast_ground_y(stage_enemies[i].x);
}

static void room_enemies(u8 room)
{
  u16 base = (u16)room << 8;
  stage_enemies[0] = (StageEnemy){base+140,160,base+100,base+235,2,1,1,0};
  stage_enemies[1] = (StageEnemy){base+210,160,base+180,base+235,2,1,1,0};
  place_patrol();
}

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
static void update_camera(u8 initial)
{
  u8 previous_screen = screen_no;
  camera_x = stage_player.x > 120 ? stage_player.x - 120 : 0;
  if (camera_x > (STAGE_SCREENS - 1) * 256)
    camera_x = (STAGE_SCREENS - 1) * 256;
  screen_no = camera_x >> 8;
  if (initial || screen_no < previous_screen) draw_screen(screen_no);
  if (screen_no + 1 < STAGE_SCREENS &&
      (initial || screen_no > previous_screen || previous_screen > screen_no + 1))
    draw_screen(screen_no + 1);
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
  walk_tick = encounter_started = 0;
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
  /* A legacy save may still be on the old flat floor inside the cliff. */
  coast_land(0);
  stage_combat_init(&stage_combat, stage_enemies,
                    140,160,100,170, 210,160,180,235);
  room_no = (u8)(stage_player.x >> 8);
  room_enemies(room_no);

  /* plane B stays clear behind the stage */
  bios_plane_fill(
    to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W,
    63, 31, 0);
}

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
  coast_land(follow_ground);
  if (jumped) engine_audio_command(CMD_PLAY_SFX, CITY_SFX_JUMP);
  if (stage_player.x >= 64) encounter_started = 1;
  u8 room = (u8)(stage_player.x >> 8);
  if (room != room_no) {
    room_no = room;
    room_enemies(room);
  }
  if (!stage_player.grounded || stage_player.slide_timer || stage_player.x == previous_x)
    walk_tick = 0;
  else if (++walk_tick > 48) walk_tick = 1;
  u8 hit = stage_items_attack(&stage_combat, stage_enemies,
                             attack && !stage_player.slide_timer,
                             stage_player.x, stage_player.y, SPAWN_X, SPAWN_Y,
                             1, stage_player.slide_timer != 0);
  place_patrol();
  if (stage_player.slide_timer && stage_combat_slide_power(
        &stage_combat, stage_enemies, stage_player.x, stage_player.y,
        &stage_player.slide_hit, campaign_items.power)) hit = 1;
  if (attack && !stage_player.slide_timer)
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_SWORD);
  if (hit || stage_combat.hp < old_hp)
    engine_audio_command(CMD_PLAY_SFX, stage_combat.hp < old_hp ? CITY_SFX_HURT : CITY_SFX_HIT);
  update_camera(0);
}

#include "phase2_actor.h"

static void player_draw(void)
{
  u8 frame = phase2_pose(&stage_player, stage_combat.attack_flash, walk_tick);
  u8 flip = !stage_combat.facing;
  draw_actor(0, PLAYER_TILE + frame * PLAYER_FRAME_TILES,
             (s16)stage_player.x - camera_x - (flip ? 40 : 8),
             (s16)stage_player.y - 32,
             64, 48, 3, flip, !stage_combat.game_over && !(stage_combat.invulnerable & 4), 11);
  for (u8 i = 0; i < STAGE_ENEMY_MAX; ++i) {
    StageEnemy *e = &stage_enemies[i];
    s16 x = e->x - (s16)camera_x - 16;
    draw_actor(4 + i * 4, ENEMY_TILE, x, e->y - 48, 48, 64, 2,
               e->direction, encounter_started && e->alive && !(e->hit_flash & 1)
                             && x > -48 && x < 256, 11);
  }
  stage_items_draw(11, 0, camera_x, 0, 256);
  phase2_scroll(camera_x);
  bios_copy_sprlist();
  if (displayed_hp != stage_combat.hp) {
    static u16 hud[32 * 5];
    for (u16 i = 0; i < 32 * 5; ++i) hud[i] = res_stage2_hud[i];
    for (u8 i = (stage_combat.hp + 1) / 2; i < 12; ++i) hud[32 + 4 + i] = 0;
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W, 31, 4, hud);
    displayed_hp = stage_combat.hp;
  }
}

void main(void)
{
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(stage_vdp_regs);
  bios_vdp_disp_disable();
  stage_load();
  stage_items_begin(SCENE_ID, &stage_combat.hp);
  stage_items_upload();
  update_camera(1);
  player_draw();
  engine_repeat_cdda(24); /* Coast, original PCE track 40. */
  /* Keep the old palette and any partially uploaded tiles off screen. */
  phase2_reveal((Palette *)&res_stage2_state_pal[0]);

  for (;;)
  {
    bios_vblank_wait_default();
    stage_input();
    if (stage_items_game_over()) return;
    stage_items_tick(0, stage_player.x + 8, stage_player.y + 16, &stage_combat.hp,
                       !stage_combat.game_over, stage_combat.facing,
                       stage_combat.attack_flash && !stage_spell_input());
    player_draw();

    if (stage_combat_exit_ready(stage_enemies, stage_player.x, STAGE_EXIT_X)) {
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
