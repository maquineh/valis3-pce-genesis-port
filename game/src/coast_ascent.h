/* Local PCE poses $ae87..$af0a. Patrol records 12,16,20,24. */
#define ASCENT_TILE 1024
#include "coast_scorpion.h"
#include "coast_storm.h"
static void hurt(u8 damage)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.invulnerable=60;
  stage_combat.hp=stage_combat.hp>damage?stage_combat.hp-damage:0;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}
#include "falls_plants.h"
static u8 scorpion_pose;
static u8 flash_age;

static u8 coast_band;
static u16 coast_cleared;

static void coast_spawn(u8 band)
{
  static const u16 spawns[][4]={
    /* Center, support height, left and right center limits in half pixels. */
    {744,320,1247,1536},{1864,224,3103,3808},
    {2312,252,4255,5152},{2776,192,5279,5600}
  };
  coast_band=band;
  const u16 *loc=spawns[band];
  u16 flags=coast_cleared>>band;
  s16 x=loc[0]-8;

  stage_enemies[0]=(StageEnemy){x,loc[1]-16,loc[2]-16,loc[3]-16,12,!(flags&1),0,0};

  scorpion_reset(x);
  scorpion_pose=0;
  flash_age=0;
}

static void ascent_reset(void)
{
  storm_reset();
  plants_reset(1);
  flash_age=0;
  coast_cleared=0;
  coast_band=255;
  stage_enemies[0].alive=0;
}

static void ascent_step(void)
{
  storm_step();
  plants_step(camera_x,0);
  StageEnemy *s = stage_enemies;

  s16 px = stage_player.x;
  u8 band=px<1296?0:px<2080?1:px<2536?2:3;
  if (band!=coast_band) coast_spawn(band);
  if (flash_age) --flash_age;
  if (s->alive && !s->hit_flash && px>=s->x-192 && px<s->x+192) {
    scorpion_pose=scorpion_step(s,px,stage_player.y,s->left,s->right);
    if (band==1 || band==2) {
      s16 h=(s->x+8)/2-(band==1?680:904);
      s16 low=band==1?144:192,high=band==1?224:320;
      s->y=(h<low?low:h>high?high:h)-16;
    }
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
