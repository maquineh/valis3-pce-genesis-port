/* Local PCE poses $ae87..$af0a. Timing and pursuit distances are estimates. */
#define ASCENT_TILE 1024
static u8 scorpion_pose, sting_tick, wing_tick, walk_age, dive_tick;
static u8 flash_age[2];
static s16 dive_x;

static void ascent_reset(void)
{
  scorpion_pose = sting_tick = wing_tick = walk_age = dive_tick = 0;
  flash_age[0] = flash_age[1] = 0;
  stage_enemies[0] = (StageEnemy){602,112,496,624,2,1,0,0};
  stage_enemies[1] = (StageEnemy){830,68,712,856,2,1,0,0};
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
  for (u8 i=0;i<2;++i) if (flash_age[i]) --flash_age[i];
  if (s->alive && !s->hit_flash && px >= 456 && px < 672) {
    s16 dx = px - s->x;
    if (!sting_tick) {
      s->direction = dx > 0;
      if (dx >= -46 && dx <= 46) sting_tick = 1;
    }
    if (sting_tick) {
      u8 t = sting_tick++;
      scorpion_pose = t <= 6 ? 4 : t <= 9 ? 5 : t <= 19 ? 6 :
                      t <= 22 ? 5 : t <= 28 ? 4 : 0;
      if (t == 42) sting_tick = 0;
    } else {
      s->x = approach(s->x, px, 1);
      if (s->x < s->left) s->x = s->left;
      if (s->x > s->right) s->x = s->right;
      if (++walk_age >= 30) walk_age = 0;
      scorpion_pose = walk_age < 8 ? 0 : walk_age < 19 ? 1 :
                      walk_age < 27 ? 2 : 3;
    }
  } else if (px < 456 || px >= 672) sting_tick = scorpion_pose = 0;

  if (!f->alive || f->hit_flash) return;
  ++wing_tick;
  if (!dive_tick) {
    f->y = 66 + bob[(wing_tick >> 2) & 15];
    if (px >= 700 && px < 872) {
      dive_x = px;
      dive_tick = 1;
    }
  } else {
    u8 t = dive_tick++;
    if (t <= 22) {
      f->y = approach(f->y, 56, 1);
      f->x = approach(f->x, dive_x, 1);
    } else if (t <= 52) {
      f->x = approach(f->x, dive_x, 4);
      f->y = approach(f->y, 138, 3);
    } else {
      f->y = approach(f->y, 66, 2);
      f->x = approach(f->x, 830, 3);
      if (t >= 108) dive_tick = 0;
    }
  }
}

static void ascent_hit(void)
{
  for (u8 i=0;i<2;++i) {
    if (stage_enemies[i].hit_flash >= 5 && !flash_age[i])
      flash_age[i] = 5;
    if (!stage_enemies[i].alive) stage_enemies[i].hit_flash = 0;
  }
  StageEnemy *s = stage_enemies;
  if (!s->alive || s->hit_flash || scorpion_pose != 6 ||
      stage_combat.invulnerable || stage_combat.game_over ||
      stage_player.slide_timer || stage_player.y+16 <= s->y-20 ||
      stage_player.y >= s->y+4) return;
  s16 dx = s->direction ? stage_player.x-s->x : s->x-stage_player.x;
  if (dx < 0 || dx > 47) return;
  stage_combat.hp = stage_combat.hp > 8 ? stage_combat.hp-8 : 0;
  stage_combat.invulnerable = 60;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}
