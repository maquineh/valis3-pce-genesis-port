/* Local PCE poses $ae87..$af0a. Flyer movement and patrol bounds remain estimates. */
#define ASCENT_TILE 1024
#include "coast_scorpion.h"
static u8 scorpion_pose, wing_tick, dive_tick;
static u8 flash_age[2];
static s16 dive_x,home_x,home_y;
static u8 coast_band;
static u16 coast_cleared;

static void coast_spawn(u8 band)
{
  static const u16 spawns[][4]={
    {448,336,320,352},{672,320,888,352},{1400,160,1144,320},
    {1856,224,1632,144},{2376,160,2192,144},{2840,160,2672,192}
  };
  coast_band=band;
  const u16 *loc=spawns[band];
  u16 flags=coast_cleared>>(band*2);
  s16 x=loc[0];
  home_x=loc[2]; home_y=loc[3]-68;
  stage_enemies[0]=(StageEnemy){x,loc[1]-16,x-40,x+36,2,!(flags&1),0,0};
  stage_enemies[1]=(StageEnemy){home_x,home_y,0,0,2,!(flags&2),0,0};
  scorpion_reset(x);
  scorpion_pose=dive_tick=0;
  flash_age[0]=flash_age[1]=0;
}

static void ascent_reset(void)
{
  scorpion_pose = wing_tick = dive_tick = 0;
  flash_age[0] = flash_age[1] = 0;
  coast_cleared=0;
  coast_spawn(stage_player.x>>9);
}

static s16 approach(s16 x, s16 target, s16 speed)
{
  if (x + speed < target) return x + speed;
  if (x - speed > target) return x - speed;
  return target;
}

static void ascent_step(void)
{
  static const s8 bob[] = {0,2,4,5,6,5,4,2,0,-2,-4,-5,-6,-5,-4,-2};
  StageEnemy *s = stage_enemies;
  StageEnemy *f = s+1;
  s16 px = stage_player.x;
  if ((px>>9)!=coast_band) coast_spawn(px>>9);
  for (u8 i=0;i<2;++i) if (flash_age[i]) --flash_age[i];
  if (s->alive && !s->hit_flash && px >= s->left-108 && px < s->right+108) {
    scorpion_pose=scorpion_step(s,px,stage_player.y,s->left,s->right);
  }

  if (!f->alive || f->hit_flash) return;
  ++wing_tick;
  if (!dive_tick) {
    f->y = home_y + bob[(wing_tick >> 2) & 15];
    if (px >= home_x-124 && px < home_x+80) {
      dive_x = px;
      dive_tick = 1;
    }
  } else {
    u8 t = dive_tick++;
    if (t <= 22) {
      f->y = approach(f->y, home_y-10, 1);
      f->x = approach(f->x, dive_x, 1);
    } else if (t <= 52) {
      f->x = approach(f->x, dive_x, 4);
      f->y = approach(f->y, home_y+52, 3);
    } else {
      f->y = approach(f->y, home_y, 2);
      f->x = approach(f->x, home_x, 3);
      if (t >= 108) dive_tick = 0;
    }
  }
}

static void ascent_hit(void)
{
  for (u8 i=0;i<2;++i) {
    if (stage_enemies[i].hit_flash >= 5 && !flash_age[i])
      flash_age[i] = 5;
    if (!stage_enemies[i].alive) {
      stage_enemies[i].hit_flash=0;
      coast_cleared|=1u<<(coast_band*2+i);
    }
  }
  StageEnemy *s = stage_enemies;
  if (!s->alive || s->hit_flash || scorpion_pose != 6 ||
      stage_combat.invulnerable || stage_combat.game_over ||
      stage_player.slide_timer || stage_player.y+16 <= s->y-20 ||
      stage_player.y >= s->y+4) return;
  s16 dx = s->direction ? stage_player.x-s->x : s->x-stage_player.x;
  if (dx < 0 || dx > 47) return;
  stage_combat.hp = stage_combat.hp > 4 ? stage_combat.hp-4 : 0;
  stage_combat.invulnerable = 60;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}
