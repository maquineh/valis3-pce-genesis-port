/* Local PCE poses $ae87..$af0a. Scorpion patrol bounds remain estimates. */
#define ASCENT_TILE 1024
#include "coast_scorpion.h"
#include "coast_storm.h"
static u8 scorpion_pose;
static u8 flash_age;

static u8 coast_band;
static u16 coast_cleared;

static void coast_spawn(u8 band)
{
  static const u16 spawns[][2]={
    {448,336},{672,320},{1400,160},
    {1856,224},{2376,160},{2840,160}
  };
  coast_band=band;
  const u16 *loc=spawns[band];
  u16 flags=coast_cleared>>band;
  s16 x=loc[0];

  stage_enemies[0]=(StageEnemy){x,loc[1]-16,x-40,x+36,2,!(flags&1),0,0};

  scorpion_reset(x);
  scorpion_pose=0;
  flash_age=0;
}

static void ascent_reset(void)
{
  storm_reset();
  flash_age=0;
  coast_cleared=0;
  coast_spawn(stage_player.x>>9);
}

static void ascent_step(void)
{
  storm_step();
  StageEnemy *s = stage_enemies;

  s16 px = stage_player.x;
  if ((px>>9)!=coast_band) coast_spawn(px>>9);
  if (flash_age) --flash_age;
  if (s->alive && !s->hit_flash && px >= s->left-108 && px < s->right+108) {
    scorpion_pose=scorpion_step(s,px,stage_player.y,s->left,s->right);
  }

}

static void ascent_hit(void)
{
  StageEnemy *s=stage_enemies;
  if (s->hit_flash>=5 && !flash_age) flash_age=5;
  if (!s->alive) {
    s->hit_flash=0;
    coast_cleared|=1u<<coast_band;
  }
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
