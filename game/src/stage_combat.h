#ifndef VALIS3_STAGE_COMBAT_H
#define VALIS3_STAGE_COMBAT_H

/* Small combat loop for the captured-scene prototypes. Enemy placement and
 * patrol limits are authored placeholders until original gameplay data is
 * available; this is not a reconstruction of the PCE enemy tables. */
#ifndef STAGE_ENEMY_MAX
#define STAGE_ENEMY_MAX 2
#endif
#ifndef STAGE_COMBAT_COUNT
#define STAGE_COMBAT_COUNT STAGE_ENEMY_MAX
#endif
#define STAGE_PLAYER_HP 3

typedef struct {
  short x, y, left, right;
  unsigned char hp, alive, direction, hit_flash;
} StageEnemy;

#if defined(COAST_WORLD) || defined(WATERFALL_ROOM)
#include "stage2_boxes.h"
#endif

typedef struct {
  unsigned char hp, invulnerable, attack_cooldown, facing;
  unsigned char attack_flash, game_over, death_timer;
} StageCombat;

typedef struct {
  unsigned char damage, cooldown, reach, contact_damage, sweep, freeze;
} StageAttackStyle;

/* game_over and death_timer start at offset 5. Merging the stores into
 * one word would trigger a 68000 address error on death or respawn. */
static void stage_combat_set_dead(volatile StageCombat *c, unsigned char dead)
{
  c->game_over = dead;
  c->death_timer = dead ? 45 : 0;
}

/* The 68000 requires word and long writes at even addresses. Keep the
 * initialization of adjacent byte fields as separate stores when inlined. */
static void stage_combat_init(volatile StageCombat *c, StageEnemy *e,
                              short x1, short y1, short l1, short r1,
                              short x2, short y2, short l2, short r2)
{
  c->hp = STAGE_PLAYER_HP; c->invulnerable = 0; c->attack_cooldown = 0;
  c->facing = 1; c->attack_flash = 0;
  stage_combat_set_dead(c, 0);
  e[0].x=x1; e[0].y=y1; e[0].left=l1; e[0].right=r1;
  e[0].hp=2; e[0].alive=1; e[0].direction=1; e[0].hit_flash=0;
  e[1].x=x2; e[1].y=y2; e[1].left=l2; e[1].right=r2;
  e[1].hp=2; e[1].alive=1; e[1].direction=1; e[1].hit_flash=0;
}

#ifdef GALLERY_ROOM
static unsigned char gallery_target(unsigned char i,short l,short r,short top,short bottom);
static unsigned char gallery_contact(unsigned char i,short x,short y,unsigned char normal);
#endif
#ifdef KEEP_WORLD
static unsigned char keep_slide(unsigned char i,short px,short py);
static unsigned char keep_contact(unsigned char i,short px,short py);
static unsigned char keep_target(unsigned char i,short left,short right,short y,short h);
#endif

static unsigned char stage_combat_step_tuned(StageCombat *c, StageEnemy *e,
                                        unsigned char attack,
                                        unsigned short px, unsigned short py,
                                        unsigned short spawn_x, unsigned short spawn_y,
                                        unsigned char move_enemies,
                                        unsigned char crouch, StageAttackStyle style)
{
  unsigned char i, hit = 0;
  if (c->game_over) return 0;
  if (c->invulnerable) --c->invulnerable;
  if (c->attack_cooldown) --c->attack_cooldown;
  if (c->attack_flash) --c->attack_flash;
  if (attack && !crouch && !c->attack_cooldown && !c->game_over) {
    short edge = (short)px + (c->facing ? style.reach : 12 - style.reach);
    c->attack_cooldown=style.cooldown; c->attack_flash=7;
    for (i=0; i<STAGE_COMBAT_COUNT; ++i) {
#ifdef KEEP_WORLD
      short left=style.sweep?(short)px-style.reach:c->facing?(short)px:edge;
      short right=style.sweep?(short)px+style.reach:c->facing?edge:(short)px+12;
      if (e[i].alive && keep_target(i,left,right,py,style.sweep?2560:6)) {
#elif defined(GALLERY_ROOM)
      short left=style.sweep?(short)px-style.reach:c->facing?(short)px:edge;
      short right=style.sweep?(short)px+style.reach:c->facing?edge:(short)px+12;
      if (e[i].alive && gallery_target(i,left,right,style.sweep?-512:(short)py,
                                      style.sweep?2560:(short)py+16)) {
#elif defined(COAST_WORLD) || defined(WATERFALL_ROOM)
      short center=style.sweep ? (short)px+8 : ((short)px+edge+(c->facing ? 0 : 12))/2;
      if (e[i].alive && !e[i].hit_flash &&
          ascent_target(i,e+i,center,py+8,style.sweep ? style.reach : style.reach/2,
                        style.sweep ? 2560 : 8)) {
#else
      short ex;
      if (!e[i].alive || (!style.sweep && (e[i].y + 16 < py || e[i].y > py + 16))) continue;
      ex=e[i].x;
      if (style.sweep ? ex >= (short)px - style.reach && ex <= (short)px + style.reach
          : (c->facing ? ex >= (short)px && ex <= edge : ex + 16 >= edge && ex <= (short)px)) {
#endif
        e[i].hp = e[i].hp > style.damage ? e[i].hp - style.damage : 0;
        e[i].hit_flash=style.freeze ? 24 : 6;
        if (!e[i].hp) e[i].alive=0;
        hit=1;
      }
    }
  }
  for (i=0; i<STAGE_COMBAT_COUNT; ++i) {
    short ex;
    if (!e[i].alive) continue;
    if (e[i].hit_flash) --e[i].hit_flash;
#if defined(COAST_WORLD) || defined(WATERFALL_ROOM)
    if (e[i].hit_flash) continue;
#else
    if (e[i].hit_flash > 6) continue;
#endif
    if (move_enemies) {
      e[i].x += e[i].direction ? 1 : -1;
      if (e[i].x <= e[i].left) { e[i].x=e[i].left; e[i].direction=1; }
      if (e[i].x >= e[i].right) { e[i].x=e[i].right; e[i].direction=0; }
    }
#ifdef KEEP_WORLD
    unsigned char damage=keep_contact(i,px,py);
    if (!crouch && !c->invulnerable && damage) {
      c->hp=c->hp>damage?c->hp-damage:0;
      c->invulnerable=90;
#elif defined(GALLERY_ROOM)
    unsigned char damage=gallery_contact(i,px,py,style.contact_damage);
    if (!crouch && !c->invulnerable && damage) {
      c->hp=c->hp>damage?c->hp-damage:0;
      c->invulnerable=60;
#elif defined(COAST_WORLD) || defined(WATERFALL_ROOM)
    unsigned char damage=ascent_contact(i,e+i,px,py);
    if (!crouch && !c->invulnerable && damage) {
      c->hp=c->hp>damage?c->hp-damage:0;
      c->invulnerable=ASCENT_HURT;
#else
    ex=e[i].x;
    if (!crouch && !c->invulnerable && py < e[i].y+16 && py+16 > e[i].y &&
        (short)px < ex+16 && (short)px+16 > ex) {
#if defined(ROAD_WORLD)
      unsigned char damage=i==9?5:trial?4:style.contact_damage;
#else
      unsigned char damage=style.contact_damage;
#endif
      c->hp = c->hp > damage ? c->hp - damage : 0;
      c->invulnerable=60;
#endif
      if (!c->hp) { stage_combat_set_dead(c, 1); return 0; }
    }
  }
  (void)spawn_x; (void)spawn_y;
  return hit;
}

static unsigned char stage_combat_step_pose(StageCombat *c, StageEnemy *e,
                                        unsigned char attack,
                                        unsigned short px, unsigned short py,
                                        unsigned short spawn_x, unsigned short spawn_y,
                                        unsigned char move_enemies, unsigned char crouch)
{
  return stage_combat_step_tuned(c, e, attack, px, py, spawn_x, spawn_y, move_enemies,
                                crouch, (StageAttackStyle){1,18,30,1,0,0});
}

static unsigned char stage_combat_step_ex(StageCombat *c, StageEnemy *e,
                                        unsigned char attack,
                                        unsigned short px, unsigned short py,
                                        unsigned short spawn_x, unsigned short spawn_y,
                                        unsigned char move_enemies)
{
  return stage_combat_step_pose(c, e, attack, px, py, spawn_x, spawn_y,
                                move_enemies, 0);
}

#ifdef STAGE_LONG_SLIDE
typedef unsigned long StageSlideMask;
#elif defined(STAGE_WIDE_SLIDE)
typedef unsigned short StageSlideMask;
#else
typedef unsigned char StageSlideMask;
#endif

/* A sliding body hits each enemy at most once per slide. */
static unsigned char stage_combat_slide_power(StageCombat *c, StageEnemy *e,
                                               unsigned short px, unsigned short py,
                                               StageSlideMask *hit_mask, unsigned char power)
{
  unsigned char i, hit = 0;
  for (i=0; i<STAGE_COMBAT_COUNT; ++i) {
    if (!e[i].alive || (*hit_mask & ((StageSlideMask)1 << i))) continue;
#ifdef KEEP_WORLD
    if (!e[i].hit_flash && keep_slide(i,px,py)) {
#elif defined(GALLERY_ROOM)
    if (gallery_target(i,(short)px-4,px+20,py+8,py+16)) {
#elif defined(COAST_WORLD) || defined(WATERFALL_ROOM)
    const AscentBox *b=ascent_box(i);
    if (!e[i].hit_flash && ascent_overlap((short)px-e[i].x,(short)py+8-e[i].y-b->body_y,
                                         3+b->body_rx,8+b->body_ry)) {
#else
    if (py + 8 < e[i].y + 16 && py + 16 > e[i].y &&
        (short)px - 4 < e[i].x + 16 && (short)px + 20 > e[i].x) {
#endif
#if defined(COAST_WORLD) || defined(WATERFALL_ROOM)
      (void)power;
      e[i].hp=e[i].hp>3?e[i].hp-3:0;
      e[i].hit_flash=ASCENT_FLASH;
#elif defined(KEEP_WORLD)
      e[i].hp=e[i].hp>3?e[i].hp-3:0;
      e[i].hit_flash=10;
#else
      e[i].hp = e[i].hp > power ? e[i].hp - power : 0;
      e[i].hit_flash=6;
#endif
      if (!e[i].hp) e[i].alive=0;
      *hit_mask |= (StageSlideMask)((StageSlideMask)1 << i);
      hit=1;
    }
  }
  (void)c;
  return hit;
}

static unsigned char stage_combat_slide_damage(StageCombat *c, StageEnemy *e,
                                               unsigned short px, unsigned short py,
                                               StageSlideMask *hit_mask)
{
  return stage_combat_slide_power(c, e, px, py, hit_mask, 1);
}

static unsigned char stage_combat_step(StageCombat *c, StageEnemy *e,
                                        unsigned char attack,
                                        unsigned short px, unsigned short py,
                                        unsigned short spawn_x, unsigned short spawn_y)
{
  return stage_combat_step_ex(c, e, attack, px, py, spawn_x, spawn_y, 1);
}

static void stage_combat_respawn(StageCombat *c, StageEnemy *e,
                                 unsigned short spawn_x, unsigned short spawn_y)
{
  unsigned char i;
  c->hp=STAGE_PLAYER_HP; c->invulnerable=60;
  stage_combat_set_dead(c, 0);
  for (i=0; i<STAGE_ENEMY_MAX; ++i) {
    e[i].alive=1; e[i].hp=2; e[i].hit_flash=0;
    if (e[i].x < spawn_x) e[i].direction=1;
    else e[i].direction=0;
  }
  (void)spawn_y;
}

static void stage_combat_face(StageCombat *c, int left, int right)
{
  if (left && !right) c->facing=0;
  else if (right && !left) c->facing=1;
}

static int stage_combat_cleared(const StageEnemy *e)
{
  unsigned char i;
  for (i=0; i<STAGE_ENEMY_MAX; ++i) if (e[i].alive) return 0;
  return 1;
}

static int stage_combat_exit_ready(const StageEnemy *e, unsigned short x,
                                   unsigned short exit_x)
{
  return stage_combat_cleared(e) && x >= exit_x;
}
#endif
