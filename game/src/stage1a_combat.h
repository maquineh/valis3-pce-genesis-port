#ifndef VALIS_STAGE1A_COMBAT_H
#define VALIS_STAGE1A_COMBAT_H

enum {
  STG1A_FLYER_SPAWN_AT = 239,
  STG1A_FLYER_WALL_X = 248,
  STG1A_FLYER_DIVE_DISTANCE = 80,
  STG1A_FLYER_DIVE_START = 289 - STAGE1A_TYPE2_TRACE_FIRST_UPDATE,
  STG1A_FLYER_HP = 2,
  STG1A_CONTACT_DAMAGE = 2,
  STG1A_DASH_DAMAGE = 3,
  STG1A_ACTION_CHARGE_MAX = 43,
  STG1A_PLAYER_HURT_TICKS = 90,
  STG1A_FLYER_HURT_TICKS = 10,
  STG1A_PLAYER_HIT = 1,
  STG1A_FLYER_HIT = 2
};

typedef struct {
  s16 x_q4, y_q4;
  u16 trace_index;
  u8 active, frame_index, contact_active, hp;
  u8 hit_timer, player_hit_timer, path_started;
  s8 player_knockback_direction;
  s16 path_offset_x_q4, path_offset_y_q4;
} Stage1AFlyer;

typedef struct {
  s16 x, y;
  s8 dx;
  u8 ticks, damage, hit_flyer;
} Stage1AWave;

static void stage1a_wave_start(Stage1AWave *wave, u16 x, u16 feet, u8 flip, u8 charged)
{
  *wave = (Stage1AWave){(s16)x + (flip ? -16 : 16), (s16)feet - 20,
                       flip ? -2 : 2, charged ? 24 : 8, charged ? 3 : 2, 0};
}

static void stage1a_flyer_damage(Stage1AFlyer *enemy, u8 damage)
{
  enemy->hp = enemy->hp > damage ? enemy->hp - damage : 0;
  enemy->hit_timer = enemy->hp ? STG1A_FLYER_HURT_TICKS : 0;
}

static u8 stage1a_wave_step(Stage1AWave *wave, Stage1AFlyer *enemy, u16 camera_x)
{
  if (!wave->ticks || !--wave->ticks) return 0;
  wave->x += wave->dx;
  /* Retail $62EA..$6316 retires the wave outside [-16, 272) pixels.
   * The native left-facing shot reaches -16, then retires at -18. */
  s16 screen_x = wave->x - (s16)camera_x;
  if (screen_x < -16 || screen_x >= 272) {
    wave->ticks = 0;
    return 0;
  }
  if (!enemy->active || !enemy->hp || enemy->hit_timer || wave->hit_flyer) return 0;

  /* PCE $C446 adds the shot's 2x22 radii to Type 2's 12x10 radii.
   * It truncates the absolute Q4 separation before comparing each axis. */
  s16 dx_q4 = wave->x * 16 - enemy->x_q4;
  s16 dy_q4 = (wave->y + 12) * 16 - enemy->y_q4;
  if (dx_q4 <= -15 * 16 || dx_q4 >= 15 * 16 ||
      dy_q4 <= -33 * 16 || dy_q4 >= 33 * 16) return 0;

  wave->hit_flyer = 1;
  stage1a_flyer_damage(enemy, wave->damage);
  return STG1A_FLYER_HIT;
}

static void stage1a_flyer_apply_trace(Stage1AFlyer *enemy)
{
  const Stage1AType2Trace *step =
    &stage1a_type2_trace[enemy->trace_index];
  if (!step->active) {
    enemy->active = 0;
    enemy->contact_active = 0;
    enemy->path_offset_x_q4 = 0;
    enemy->path_offset_y_q4 = 0;
    return;
  }
  if (!enemy->active) enemy->hp = step->hp;
  enemy->active = 1;
  enemy->x_q4 = step->x_q4 + enemy->path_offset_x_q4;
  enemy->y_q4 = step->y_q4 + enemy->path_offset_y_q4;
  /* Keep this byte store separate from contact_active, which follows an
   * odd address in the 68000 layout. */
  *(volatile u8 *)&enemy->frame_index = step->frame_index;
  enemy->contact_active = step->contact_active;
}

static void stage1a_flyer_step(Stage1AFlyer *enemy, u16 *player_x)
{
  if (enemy->hit_timer) --enemy->hit_timer;
  u8 hurt_ticks = enemy->player_hit_timer;
  if (hurt_ticks) {
    --hurt_ticks;
    u8 age = STG1A_PLAYER_HURT_TICKS - hurt_ticks;
    /* PCE trace: 31 held updates, then three Q4 decay steps at ages
     * 33, 35 and 39. The hurt timer supplies the elapsed-update clock. */
    if (age <= 31 || age == 33 || age == 35 || age == 39) {
      if (enemy->player_knockback_direction < 0) {
        if (*player_x) --*player_x;
      } else if (*player_x < STG1A_FLYER_WALL_X) {
        ++*player_x;
      }
    }
    enemy->player_hit_timer = hurt_ticks;
  }
  if (!enemy->path_started) {
    if (*player_x < STG1A_FLYER_SPAWN_AT) return;
    enemy->path_started = 1;
    enemy->trace_index = 0;
    stage1a_flyer_apply_trace(enemy);
    return;
  }
  if (!enemy->hp) return;
  s16 approach_q4 = enemy->x_q4 - (s16)(*player_x * 16);
  if (*player_x == STG1A_FLYER_WALL_X &&
      approach_q4 >= 0 && approach_q4 < STG1A_FLYER_DIVE_DISTANCE * 16 &&
      enemy->trace_index + 1 < STG1A_FLYER_DIVE_START) {
    /* Reuse the relative dive motion from the current approach position. */
    const Stage1AType2Trace *lead_in =
      &stage1a_type2_trace[STG1A_FLYER_DIVE_START - 1];
    enemy->path_offset_x_q4 = enemy->x_q4 - lead_in->x_q4;
    enemy->path_offset_y_q4 = enemy->y_q4 - lead_in->y_q4;
    enemy->trace_index = STG1A_FLYER_DIVE_START;
  } else if (enemy->trace_index + 1 < STAGE1A_TYPE2_TRACE_COUNT) {
    ++enemy->trace_index;
  } else {
    enemy->trace_index = STAGE1A_TYPE2_TRACE_LOOP_INDEX;
  }
  stage1a_flyer_apply_trace(enemy);
}

/* Type 2's source centre is 12 px above its anchor. Whole-pixel overlap
 * limits come from the original $C23C routine and its 12.4 truncation. */
static u8 stage1a_flyer_contact(Stage1AFlyer *enemy, u16 x, u16 feet,
                               u8 crouch, u8 dash, u8 flip, u8 *hp)
{
  if (!enemy->active || !enemy->hp || enemy->hit_timer) return 0;
  /* PCE body contact damages Valis independently of Type 2's contact flag. */
  if (!dash && enemy->player_hit_timer) return 0;
  s16 dx = (s16)x - (enemy->x_q4 >> 4);
  s16 centre_offset = crouch ? 16 : dash ? 8 : 24;
  s16 dy_q4 = ((s16)feet - centre_offset + 12) * 16 - enemy->y_q4;
  s16 vertical_q4 = (crouch ? 25 : dash ? 19 : 33) * 16;
  if (dx < -15 || dx > 15 ||
      dy_q4 <= -vertical_q4 || dy_q4 >= vertical_q4)
    return 0;
  if (dash) {
    stage1a_flyer_damage(enemy, STG1A_DASH_DAMAGE);
    return STG1A_FLYER_HIT;
  }
  *hp = *hp > STG1A_CONTACT_DAMAGE ? *hp - STG1A_CONTACT_DAMAGE : 0;
  /* PCE direction bit: facing left (flip=1) produces +X impulse here. */
  enemy->player_hit_timer = STG1A_PLAYER_HURT_TICKS;
  enemy->player_knockback_direction = flip ? 1 : -1;
  return STG1A_PLAYER_HIT;
}

#endif
