#ifndef VALIS_STAGE1A_COMBAT_H
#define VALIS_STAGE1A_COMBAT_H

#include "stage1a_beetle.h"

enum {
  STG1A_FLYER_WALL_X = 248,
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
  BeetleMotion motion;
} Stage1AFlyer;

typedef struct {
  s16 x, y;
  s8 dx;
  u8 ticks, damage, hit_flyer, low;
} Stage1AWave;

static void stage1a_wave_start(Stage1AWave *wave, u16 x, u16 feet, u8 flip, u8 charged, u8 power)
{
  static const u8 strength[]={2,3,3,4,4,6};
  *wave = (Stage1AWave){(s16)x + (flip ? -16 : 16), (s16)feet - 20,
                       flip ? -2 : 2, (charged?24:8)+8*(power-1), strength[(power-1)*2+charged], 0, 0};
}

static void stage1a_flyer_damage(Stage1AFlyer *enemy, u8 damage)
{
  /* hp starts at byte 9. A merged clr.w of hp and hit_timer at that
   * address faults on a 68000 when an attack kills the flyer. */
  *(volatile u8 *)&enemy->hp = enemy->hp > damage ? enemy->hp - damage : 0;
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

static void stage1a_flyer_step(Stage1AFlyer *enemy, u16 *player_x, u16 camera, u16 move)
{
  if (enemy->hit_timer) --enemy->hit_timer;
  u8 hurt_ticks = enemy->player_hit_timer;
  if (hurt_ticks) {
    --hurt_ticks;
    u8 age = STG1A_PLAYER_HURT_TICKS - hurt_ticks;
    /* PCE trace: 31 held updates, then three Q4 decay steps at ages
     * 33, 35 and 39. The hurt timer supplies the elapsed-update clock. */
    if (age <= 31 || (!(move & (PAD_LEFT | PAD_RIGHT)) &&
                      (age == 33 || age == 35 || age == 39))) {
      if (enemy->player_knockback_direction < 0) {
        if (*player_x) --*player_x;
      } else if (*player_x < STG1A_FLYER_WALL_X) {
        ++*player_x;
      }
    }
    enemy->player_hit_timer = hurt_ticks;
  }
  if (!enemy->active) {
    if ((enemy->path_started && !enemy->hp) || !beetle_return(392,camera)) return;
    enemy->trace_index=0;
    enemy->frame_index=0;
    enemy->contact_active=0;
    enemy->path_started=enemy->active=1;
    /* Motion starts on an odd address in Stage1AFlyer (68000). */
    volatile BeetleMotion *motion=&enemy->motion;
    motion->vx=*player_x<392?-1:1;
    motion->vy=0;
    motion->half=motion->phase=motion->delay=motion->air=0;
    enemy->hp=STG1A_FLYER_HP;
    enemy->x_q4=392*16;
    enemy->y_q4=192*16;
    return;
  }
  if (!enemy->hp || enemy->hit_timer) return;
  s16 x=enemy->x_q4>>4, y=enemy->y_q4>>4;
  ++enemy->trace_index;
  beetle_step(*player_x,&x,&y,&enemy->motion);
  enemy->x_q4=x*16;
  enemy->y_q4=y*16+enemy->motion.half*8;
  if (beetle_outside(x,y,camera)) enemy->active=0;
  enemy->frame_index=beetle_pose(enemy->motion.air,enemy->trace_index);
}

/* Type 2's source centre is 12 px above its anchor. Whole-pixel overlap
 * limits come from the original $C23C routine and its 12.4 truncation. */
/* Native $C23C/$C396. The player's horizontal radius is 3.
 * Compare absolute Q4 distances after dropping the fractional nibble. */
static u8 stage1a_body_overlap(s16 dx16,s16 dy16,u8 rx,u8 ry,u8 slide,u8 crouch)
{
  s16 mx=(rx+4)*16;
  s16 my=(ry+(slide?9:crouch?15:23))*16;
  dy16+=(slide?8:crouch?16:24)*16;
  return dx16>-mx && dx16<mx && dy16>-my && dy16<my;
}

static u8 stage1a_flyer_contact(Stage1AFlyer *enemy, u16 x, u16 feet,
                               u8 crouch, u8 dash, u8 flip, u8 *hp)
{
  if (!enemy->active || !enemy->hp || enemy->hit_timer) return 0;
  /* PCE body contact damages Valis independently of Type 2's contact flag. */
  if (!dash && enemy->player_hit_timer) return 0;
  if (!stage1a_body_overlap(enemy->x_q4-x*16,enemy->y_q4-(feet+12)*16,
                            12,10,dash,crouch)) return 0;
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
