#ifndef VALIS_STAGE_PICKUPS_H
#define VALIS_STAGE_PICKUPS_H

#include "campaign_items.h"
#include "engine.h"
#include "stage_combat.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/vdp.h>

typedef struct {
  u16 x;
#if defined(COAST_WORLD) || defined(WATERFALL_ROOM) || defined(TOWER_ROOM) || defined(KEEP_WORLD) || defined(ROAD_WORLD)
  u16 y;
#else
  u8 y;
#endif
  u8 kind, room, boxed;
} StagePickup;

/* World-space placements for the playable layouts in this build. */
#define PICKUP(x,y,kind) {x,y,kind,0,0}
#define ITEM_CRATE(x,y,kind) {x,y,kind,0,1}
static const StagePickup stage_pickup_layout[][3] = {
  [FILE_STAGE2_MMD] = {ITEM_CRATE(240,432,ITEM_SMALL_MP), ITEM_CRATE(880,336,ITEM_POWER), ITEM_CRATE(1808,208,ITEM_HEAL)},
#ifdef WATERFALL_ROOM
  [FILE_STAGE2A2_MMD] = {ITEM_CRATE(84,2240,ITEM_SPEED), ITEM_CRATE(120,1424,ITEM_RECOVER), ITEM_CRATE(144,720,ITEM_LARGE_MP)},
#endif
  [FILE_STAGE2B_MMD] = {PICKUP(96,120,ITEM_FIRE), PICKUP(168,120,ITEM_SMALL_MP), PICKUP(296,120,ITEM_1UP)},
  [FILE_STAGE2C_MMD] = {PICKUP(148,48,ITEM_ICE), PICKUP(216,48,ITEM_HEAL), PICKUP(360,48,ITEM_LARGE_MP)},
  [FILE_STAGE2C_GREEN_MMD] = {PICKUP(96,112,ITEM_SMALL_MP), PICKUP(150,112,ITEM_FIRE), PICKUP(190,112,ITEM_HEAL)},
  [FILE_STAGE2C_B_MMD] = {ITEM_CRATE(96,152,ITEM_SPEED), PICKUP(150,152,ITEM_LARGE_MP), PICKUP(200,152,ITEM_THUNDER)},
  [FILE_STAGE2_BOSS_MMD] = {PICKUP(88,152,ITEM_RECOVER), PICKUP(112,152,ITEM_SMALL_MP), PICKUP(144,152,ITEM_THUNDER)},
  /* Slots 13..16 are unused in inventory because movies have no loot. */
  [13] = {PICKUP(120,168,ITEM_ICE), PICKUP(336,168,ITEM_HEAL), PICKUP(264,168,ITEM_RECOVER)},
  [14] = {PICKUP(160,136,ITEM_POWER), PICKUP(376,136,ITEM_FIRE), PICKUP(256,136,ITEM_RECOVER)},
  [15] = {PICKUP(128,152,ITEM_SPEED), PICKUP(304,152,ITEM_RECOVER), PICKUP(248,152,ITEM_RECOVER)},
  [FILE_STAGE3A_MMD] = {ITEM_CRATE(88,152,ITEM_POWER), PICKUP(112,152,ITEM_1UP), PICKUP(320,152,ITEM_ICE)},
  [FILE_STAGE4A_MMD] = {PICKUP(96,120,ITEM_LARGE_MP), PICKUP(136,120,ITEM_THUNDER), PICKUP(188,120,ITEM_HEAL)},
  [FILE_STAGE4A_ALT_MMD] = {PICKUP(72,88,ITEM_RECOVER), PICKUP(144,88,ITEM_SMALL_MP), ITEM_CRATE(220,88,ITEM_SPEED)},
  [FILE_STAGE1A_MMD] = {ITEM_CRATE(112,184,ITEM_HEAL), PICKUP(176,184,ITEM_LARGE_MP), {0,0,0,255,0}}
};
#undef ITEM_CRATE
#undef PICKUP

enum { STAGE_ITEM_TILE = 960, STG1A_ITEM_TILE = 1216, STAGE_PICKUP_COUNT =
#if defined(TOWER_ROOM)
  12
#elif defined(GALLERY_ROOM)
  7
#elif defined(ROAD_WORLD) || defined(COAST_WORLD)
  17
#elif defined(WATERFALL_ROOM)
  14
#elif defined(FOREST_WORLD)
  29
#elif defined(KEEP_WORLD)
  31
#elif defined(CASTLE_WORLD)
  32
#elif defined(PHASE4_WORLD)
  28
#else
  3
#endif
};
#if defined(TOWER_ROOM)
static const StagePickup fifth_stars[][STAGE_PICKUP_COUNT]={
  {
    {104,2312,9,0,1}, /* 60 */
    {72,2264,12,0,1}, /* 61 */
    {24,2024,14,0,1}, /* 62 */
    {216,1976,8,0,1}, /* 63 */
    {152,1896,11,0,1}, /* 64 */
    {152,1656,7,0,1}, /* 65 */
    {40,1384,7,0,1}, /* 66 */
    {216,1384,11,0,1}, /* 67 */
    {200,1112,8,0,1}, /* 68 */
    {200,952,5,0,1}, /* 69 */
    {216,648,9,0,1}, /* 70 */
    {232,328,13,0,1}, /* 71 */
  },
  {
    {216,2424,9,0,1}, /* 77 */
    {56,1992,6,0,1}, /* 78 */
    {40,1176,8,0,1}, /* 79 */
    {216,1320,2,0,1}, /* 80 */
    {40,1496,11,0,1}, /* 81 */
    {216,1496,7,0,1}, /* 82 */
    {200,808,11,0,1}, /* 83 */
    {120,712,7,0,1}, /* 84 */
  },
};
#elif defined(GALLERY_ROOM)
static const StagePickup fifth_stars[][STAGE_PICKUP_COUNT]={
  {
    {312,136,9,0,1}, /* 72 */
    {472,136,15,0,1}, /* 73 */
    {776,120,7,0,1}, /* 74 */
    {1224,136,10,0,1}, /* 75 */
    {1768,136,11,0,1}, /* 76 */
  },
  {
    {216,120,14,0,1}, /* 85 */
    {280,104,14,0,1}, /* 86 */
    {344,88,9,0,1}, /* 87 */
    {632,56,8,0,1}, /* 88 */
    {760,88,7,0,1}, /* 89 */
    {888,56,9,0,1}, /* 90 */
    {1128,120,15,0,1}, /* 91 */
  },
};
#elif defined(PHASE4_WORLD)
static const StagePickup fourth_stars[][STAGE_PICKUP_COUNT]={
  { /* STG4A */
    {344,136,7,0,1}, /* 60 */
    {408,136,7,0,1}, /* 61 */
    {488,136,11,0,1}, /* 62 */
    {616,136,9,0,1}, /* 63 */
    {664,136,7,0,1}, /* 64 */
    {904,104,7,0,1}, /* 65 */
    {1032,40,3,0,1}, /* 66 */
    {1256,120,8,0,1}, /* 67 */
    {1528,104,5,0,1}, /* 68 */
    {1784,120,7,0,1}, /* 69 */
    {1944,56,9,0,1}, /* 70 */
    {2104,72,7,0,1}, /* 71 */
    {2648,152,9,0,1}, /* 72 */
    {264,136,9,1,1}, /* 73 */
    {440,104,10,1,1}, /* 74 */
    {936,136,8,1,1}, /* 75 */
    {1544,136,8,1,1}, /* 76 */
    {1800,120,15,1,1}, /* 77 */
    {2024,40,5,1,1}, /* 78 */
    {2056,136,9,1,1}, /* 79 */
    {2184,136,9,1,1}, /* 80 */
    {24,104,12,0,1}, /* 81 */
    {2184,136,13,0,1}, /* 82 */
    {200,152,14,1,1}, /* 83 */
    {2312,72,12,1,1}, /* 84 */
    {2424,72,13,1,1}, /* 85 */
  },
  { /* STG4B */
    {264,120,7,0,1}, /* 60 */
    {392,120,7,0,1}, /* 61 */
    {504,120,11,0,1}, /* 62 */
    {808,88,8,0,1}, /* 63 */
    {1080,104,7,0,1}, /* 64 */
    {1144,104,7,0,1}, /* 65 */
    {1272,120,11,0,1}, /* 66 */
    {1720,88,2,0,1}, /* 67 */
    {1912,104,8,0,1}, /* 68 */
    {2104,120,15,0,1}, /* 69 */
    {2200,120,11,0,1}, /* 70 */
    {2840,40,9,0,1}, /* 71 */
    {408,40,7,1,1}, /* 72 */
    {872,56,10,1,1}, /* 73 */
    {1000,56,4,1,1}, /* 74 */
    {1480,104,9,1,1}, /* 75 */
    {1656,104,6,1,1}, /* 76 */
    {1832,40,7,1,1}, /* 77 */
    {2184,40,11,1,1}, /* 78 */
    {2680,104,15,1,1}, /* 79 */
    {472,72,9,2,1}, /* 80 */
    {1032,56,11,2,1}, /* 81 */
    {2936,104,13,0,1}, /* 82 */
    {1064,40,12,1,1}, /* 83 */
    {2376,104,14,1,1}, /* 84 */
    {1320,168,14,2,1}, /* 85 */
    {1496,168,13,2,1}, /* 86 */
  },
  { /* STG4C */
    {248,104,7,0,1}, /* 60 */
    {392,104,9,0,1}, /* 61 */
    {664,104,11,0,1}, /* 62 */
    {1000,120,7,0,1}, /* 63 */
    {1656,136,9,0,1}, /* 64 */
    {1816,56,1,0,1}, /* 65 */
    {1848,56,7,0,1}, /* 66 */
    {1880,56,11,0,1}, /* 67 */
    {2232,120,9,0,1}, /* 68 */
    {3160,152,14,0,1}, /* 69 */
    {1736,120,14,0,1}, /* 70 */
    {3320,72,13,0,1}, /* 71 */
    {3336,72,12,0,1}, /* 72 */
    {3480,136,14,0,1}, /* 73 */
    {440,104,10,1,1}, /* 74 */
    {824,136,15,1,1}, /* 75 */
    {1160,72,9,1,1}, /* 76 */
    {1976,72,13,1,1}, /* 77 */
    {936,40,9,2,1}, /* 78 */
    {1064,136,7,2,1}, /* 79 */
    {1176,40,8,2,1}, /* 80 */
    {1624,88,15,2,1}, /* 81 */
    {1912,88,9,2,1}, /* 82 */
    {3944,104,12,0,1}, /* 84 */
    {504,56,14,1,1}, /* 85 */
    {1240,40,13,1,1}, /* 86 */
    {1288,24,12,2,1}, /* 87 */
    {1304,24,14,2,1}, /* 88 */
  },
};
static u8 fourth_index;
static StagePickup room_stars[STAGE_PICKUP_COUNT];
#elif defined(CASTLE_WORLD)
static const StagePickup zone_stars[]={
  {600,88,7,0,1}, /* 60 */
  {664,88,9,0,1}, /* 61 */
  {776,72,7,0,1}, /* 62 */
  {1000,40,11,0,1}, /* 63 */
  {1080,40,8,0,1}, /* 64 */
  {1544,40,3,0,1}, /* 65 */
  {1768,56,7,0,1}, /* 66 */
  {1928,56,11,0,1}, /* 67 */
  {2008,56,9,0,1}, /* 68 */
  {2296,72,8,0,1}, /* 69 */
  {2408,88,5,0,1}, /* 70 */
  {2472,88,9,0,1}, /* 71 */
  {3000,24,15,0,1}, /* 72 */
  {3208,88,8,0,1}, /* 73 */
  {3288,88,5,0,1}, /* 74 */
  {3800,120,4,0,1}, /* 75 */
  {56,136,9,1,1}, /* 76 */
  {1464,40,14,0,1}, /* 77 */
  {120,136,10,1,1}, /* 78 */
  {824,72,8,1,1}, /* 79 */
  {1064,88,8,1,1}, /* 80 */
  {1176,88,9,1,1}, /* 81 */
  {1512,72,2,1,1}, /* 82 */
  {1624,72,8,1,1}, /* 83 */
  {1960,72,5,1,1}, /* 84 */
  {2248,88,8,1,1}, /* 85 */
  {2472,104,9,1,1}, /* 86 */
  {2632,136,11,1,1}, /* 87 */
  {2888,104,7,1,1}, /* 88 */
  {3208,120,5,1,1}, /* 89 */
  {3304,40,8,1,1}, /* 90 */
  {3384,120,15,1,1}, /* 91 */
};
#elif defined(FOREST_WORLD)
static const StagePickup zone_stars[]={
  {536,120,8,0,1}, /* 60 */
  {392,120,7,0,1}, /* 61 */
  {488,72,9,0,1}, /* 62 */
  {584,120,11,0,1}, /* 63 */
  {632,120,7,0,1}, /* 64 */
  {728,72,8,0,1}, /* 65 */
  {872,104,3,0,1}, /* 66 */
  {936,104,11,0,1}, /* 67 */
  {1224,72,9,0,1}, /* 68 */
  {1256,72,5,0,1}, /* 69 */
  {1704,136,7,0,1}, /* 70 */
  {1896,88,9,0,1}, /* 71 */
  {2152,40,9,0,1}, /* 72 */
  {2440,24,10,0,1}, /* 73 */
  {2456,24,6,0,1}, /* 74 */
  {584,120,7,1,1}, /* 75 */
  {584,120,8,1,1}, /* 76 */
  {872,120,5,1,1}, /* 77 */
  {1208,88,1,1,1}, /* 78 */
  {1432,136,11,1,1}, /* 79 */
  {1640,136,11,1,1}, /* 80 */
  {1768,88,8,1,1}, /* 81 */
  {1896,88,15,1,1}, /* 82 */
  {2184,88,5,1,1}, /* 83 */
  {40,120,12,0,1}, /* 84 */
  {1640,40,13,0,1}, /* 85 */
  {1656,40,14,0,1}, /* 86 */
  {712,136,9,1,1}, /* 87 */
  {760,136,7,1,1}, /* 88 */
};
#elif defined(KEEP_WORLD)
static const StagePickup zone_stars[]={
  {376,2424,7,0,1}, /* 60 */
  {456,2216,9,0,1}, /* 61 */
  {248,2184,8,0,1}, /* 62 */
  {40,2296,11,0,1}, /* 63 */
  {40,2216,11,0,1}, /* 64 */
  {104,2040,1,0,1}, /* 65 */
  {264,2040,8,0,1}, /* 66 */
  {456,1944,9,0,1}, /* 67 */
  {456,1832,11,0,1}, /* 68 */
  {104,1880,3,0,1}, /* 69 */
  {248,1608,5,0,1}, /* 71 */
  {440,1496,9,0,1}, /* 72 */
  {152,1512,10,0,1}, /* 73 */
  {40,1352,11,0,1}, /* 74 */
  {40,1192,6,0,1}, /* 75 */
  {296,1272,9,0,1}, /* 76 */
  {456,1144,11,0,1}, /* 77 */
  {392,1144,1,0,1}, /* 78 */
  {56,952,7,0,1}, /* 79 */
  {344,680,8,0,1}, /* 80 */
  {232,680,4,0,1}, /* 81 */
  {152,664,15,0,1}, /* 82 */
  {264,392,5,0,1}, /* 83 */
  {360,296,7,0,1}, /* 84 */
  {136,152,8,1,1}, /* 85 */
  {184,152,8,1,1}, /* 86 */
  {344,136,15,1,1}, /* 87 */
  {40,1752,13,0,1}, /* 88 */
  {472,1336,14,0,1}, /* 89 */
  {472,1272,14,0,1}, /* 90 */
  {424,696,13,0,1}, /* 91 */
};
#elif defined(ROAD_WORLD)
/* STG3B $A9BC / $A960 / $AA18. No stars in the mirror chamber. */
#define ROAD_STAR(x,y,id) {16*(x)+8,16*(y)+8,id,0,1}
static const StagePickup road_stars[]={
  ROAD_STAR(27,117,7),ROAD_STAR(35,113,9),ROAD_STAR(44,109,7),
  ROAD_STAR(57,102,7),ROAD_STAR(87,86,7),ROAD_STAR(99,80,10),
  ROAD_STAR(113,73,1),ROAD_STAR(129,65,5),ROAD_STAR(133,63,8),
  ROAD_STAR(145,57,9),ROAD_STAR(153,53,11),ROAD_STAR(163,49,11),
  ROAD_STAR(183,38,8),ROAD_STAR(188,35,15),ROAD_STAR(196,32,6),
  ROAD_STAR(213,25,7),ROAD_STAR(217,25,11)
};
#undef ROAD_STAR
_Static_assert(sizeof(road_stars)/sizeof(*road_stars)==STAGE_PICKUP_COUNT,"road stars");
#define PICKUP_AT(i) (&road_stars[i])
#elif defined(COAST_WORLD)
static const StagePickup ascent_stars[]={
  {424,296,7,0,1}, /* 60 */
  {536,296,7,0,1}, /* 61 */
  {696,264,7,0,1}, /* 62 */
  {1192,232,11,0,1}, /* 63 */
  {1432,104,8,0,1}, /* 64 */
  {1912,184,3,0,1}, /* 65 */
  {1976,216,11,0,1}, /* 66 */
  {2072,296,7,0,1}, /* 67 */
  {2552,344,5,0,1}, /* 68 */
  {2312,200,11,0,1}, /* 69 */
  {2232,88,11,0,1}, /* 70 */
  {3000,152,7,0,1}, /* 71 */
  {936,264,14,0,1}, /* 84 */
  {1784,312,12,0,1}, /* 85 */
  {2920,168,13,0,1}, /* 86 */
  {2824,88,9,0,1}, /* 87 */
  {2424,40,7,0,1}, /* 88 */
};
#elif defined(WATERFALL_ROOM)
static const StagePickup ascent_stars[]={
  {72,2376,9,0,1}, /* 72 */
  {88,2216,7,0,1}, /* 73 */
  {168,2024,8,0,1}, /* 74 */
  {40,1784,11,0,1}, /* 75 */
  {136,1480,5,0,1}, /* 76 */
  {40,1016,1,0,1}, /* 77 */
  {120,856,11,0,1}, /* 78 */
  {136,584,11,0,1}, /* 79 */
  {40,488,8,0,1}, /* 80 */
  {136,488,15,0,1}, /* 81 */
  {40,312,11,0,1}, /* 82 */
  {136,312,11,0,1}, /* 83 */
  {88,1624,10,0,1}, /* 89 */
  {200,312,12,0,1}, /* 90 */
};
#endif
#if defined(COAST_WORLD) || defined(WATERFALL_ROOM)
_Static_assert(sizeof(ascent_stars)/sizeof(*ascent_stars)==STAGE_PICKUP_COUNT,"ascent stars");
#define PICKUP_AT(i) (&ascent_stars[i])
#endif
#if defined(ROAD_WORLD) || defined(COAST_WORLD) || defined(WATERFALL_ROOM) || defined(FOREST_WORLD) || defined(KEEP_WORLD) || defined(CASTLE_WORLD) || defined(PHASE4_WORLD) || defined(GALLERY_ROOM)
#define SOURCE_STARS
#endif
#if defined(FOREST_WORLD) || defined(KEEP_WORLD) || defined(CASTLE_WORLD)
_Static_assert(sizeof(zone_stars)/sizeof(*zone_stars)==STAGE_PICKUP_COUNT,"zone stars");
#define PICKUP_AT(i) (&zone_stars[i])
#endif
#ifdef SOURCE_STARS
#ifdef GALLERY_ROOM
/* STG5A towers use full-height coordinates. The last gallery crops
 * 32 pixels from the third map row. Inventory words 16..19 are distinct. */
#define PICKUP_AT(i) (&fifth_stars[pickup_scene>=18][i])
#define PICKUP_WORD(i) campaign_items.collected[pickup_scene]
#define TAKEN_BIT(i) (1u << (i))
#elif defined(PHASE4_WORLD)
/* Each group has up to 28 stars. Reserve bits 0..2 in the secondary
 * words for their existing pickups, including the stage 2 boss arena. */
static const u8 fourth_extra[]={FILE_STAGE2C_B_MMD,FILE_STAGE4A_ALT_MMD,FILE_STAGE2_BOSS_MMD};
#define PICKUP_AT(i) (&room_stars[i])
#define PICKUP_WORD(i) campaign_items.collected[(i)<16?pickup_scene:fourth_extra[fourth_index]]
#define TAKEN_BIT(i) (1u << ((i)<16?(i):(i)-13))
#elif defined(CASTLE_WORLD)
/* The menu has no pickups. Its word stores the upper 16 STG3A flags. */
#define PICKUP_WORD(i) campaign_items.collected[(i)<16?FILE_STAGE3A_MMD:FILE_GAME_MMD]
#define TAKEN_BIT(i) (1u << ((i)&15))
#elif defined(FOREST_WORLD)
/* Boot bits 0 and 1 belong to the road and coast. */
#define PICKUP_WORD(i) campaign_items.collected[(i)<16?FILE_STAGE2B_MMD:0]
#define TAKEN_BIT(i) (1u << ((i)<16?(i):(i)-14))
#elif defined(KEEP_WORLD)
/* Share a 32-bit collection mask between the shaft and garden. */
#define PICKUP_WORD(i) campaign_items.collected[(i)<16?FILE_STAGE2C_MMD:FILE_STAGE2C_GREEN_MMD]
#define TAKEN_BIT(i) (1u << ((i)&15))
#else
/* The boot word holds the extra road and coast bits independently. */
#define PICKUP_WORD(i) campaign_items.collected[(i)<16?pickup_scene:0]
#ifdef COAST_WORLD
#define TAKEN_BIT(i) (1u << ((i)<16?(i):1))
#else
#define TAKEN_BIT(i) (1u << ((i)&15))
#endif
#endif
static u8 star_drop(u8 id)
{
  /* $6BB8 resolves the reward when the star breaks. */
  if (id==12) return ITEM_1UP;
  if (id==13) return ITEM_RECOVER;
  if (id==14) return ITEM_LARGE_MP;
  if (id==11) id=campaign_items.power==3?7:
      campaign_items.mana>(campaign_items.power==1?3:15)?9:7;
  if (id==9 && campaign_items.power==3) id=7;
  if (id==15) {
    if (campaign_items.mana<16) return ITEM_SMALL_MP;
    u16 roll=vdp_hvcounter_v;
    while (roll>=3) roll-=3;
    return ITEM_FIRE+roll;
  }
  switch (id) {
    case 1: return ITEM_FIRE;
    case 2: return ITEM_ICE;
    case 3: return ITEM_THUNDER;
    case 4: return campaign_items.lives<6?ITEM_1UP:ITEM_LARGE_MP;
    case 5: return ITEM_HEAL;
    case 6: return ITEM_RECOVER;
    case 8: return ITEM_LARGE_MP;
    case 9: return ITEM_POWER;
    case 10: return ITEM_SPEED;
    default: return ITEM_SMALL_MP;
  }
}
#else
#define PICKUP_WORD(i) campaign_items.collected[pickup_scene]
#define PICKUP_AT(i) (&stage_pickup_layout[pickup_scene][i])
#define TAKEN_BIT(i) (1u << (i))
#endif
static u8 pickup_scene, drop_ticks[STAGE_PICKUP_COUNT], drop_kind[STAGE_PICKUP_COUNT];
static u8 pickup_fx, magic_fx, magic_kind;
static u16 fx_x, fx_y;
static s16 magic_x, magic_y;

static inline void stage_items_upload(void)
{
  u16 tile = pickup_scene == FILE_STAGE1A_MMD ? STG1A_ITEM_TILE : STAGE_ITEM_TILE;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(vram_addr_from_tileidx(tile)) | VRAM_W;
  for (u16 i = 0; i < ITEM_TILE_COUNT * 16; ++i) vdp_data_16 = city_item_bin[i];
}

/* A retry abandons loose drops and visual effects. Keep campaign pickup
 * flags intact so an item already taken cannot be farmed on a new life. */
static inline void stage_items_clear_pending(void)
{
  pickup_fx = magic_fx = 0;
  for (u8 i = 0; i < STAGE_PICKUP_COUNT; ++i) drop_ticks[i] = 0;
}

static inline u8 stage_items_lose_life(void)
{
  stage_items_clear_pending();
  return campaign_lose_life();
}

static inline void stage_items_begin(u8 scene, u8 *hp)
{
  pickup_scene = scene >= FILE_STAGE3B_MMD ? 13 + scene - FILE_STAGE3B_MMD : scene;
  if (hp) *hp = campaign_items.hp;
  stage_items_clear_pending();
}

static inline u8 stage_items_cast(s16 x, s16 y)
{
  u8 kind = campaign_items.magic;
  if (kind == ITEM_NO_MAGIC) return 0;
  u8 cost = item_spell_cost(kind);
  if (campaign_items.mana < cost) return 0;
  campaign_items.mana -= cost;
  magic_kind = kind;
  magic_x = x;
  magic_y = y;
  magic_fx = 16;
  engine_audio_command(CMD_PLAY_SFX, CITY_SFX_MAGIC);
  return kind;
}

static inline u8 stage_spell_input(void)
{
  return (bios_joy1_hold & PAD_UP) && (bios_joy1_hit & PAD_C) && campaign_items.magic != ITEM_NO_MAGIC;
}

static inline void stage_items_tick(u8 room, u16 x, u16 feet, u8 *hp,
                                    u8 active, u8 right, u8 swing)
{
  if (hp) campaign_items.hp = *hp;
  if (pickup_fx) --pickup_fx;
  if (magic_fx) --magic_fx;
  if (!active) return;
  for (u8 i = 0; i < STAGE_PICKUP_COUNT; ++i) {
    const StagePickup *item = PICKUP_AT(i);
    u16 *taken = &PICKUP_WORD(i);
    u16 flag = TAKEN_BIT(i);
#if defined(PHASE4_WORLD) || defined(GALLERY_ROOM)
    if (!item->boxed) continue;
#endif
    if (item->room != room || (*taken & flag)) continue;
    s16 dx = (s16)item->x - (s16)x, dy = (s16)item->y - (s16)feet;
    u8 kind = item->kind;
    if (item->boxed) {
      if (!drop_ticks[i]) {
        s16 ahead = right ? dx : -dx;
        if (swing && ahead >= -6 && ahead <= 34 && dy > -45 && dy < 12) {
#ifdef SOURCE_STARS
          drop_ticks[i] = 240;
          drop_kind[i] = star_drop(kind);
#else
          drop_ticks[i] = ITEM_DROP_TICKS;
          drop_kind[i] = item_box_contents(kind, campaign_items.power);
#endif
        }
        continue;
      }
      if (!--drop_ticks[i]) { *taken |= flag; continue; }
      kind = drop_kind[i];
    }
    if (dx <= -14 || dx >= 14 || dy <= -45 || dy >= 4) continue;
    apply_pickup(kind, &campaign_items.hp, &campaign_items.mana, &campaign_items.power,
                 &campaign_items.speed, &campaign_items.magic, &campaign_items.lives);
    *taken |= flag;
    fx_x = item->x;
    fx_y = item->y;
    pickup_fx = 16;
    engine_audio_command(CMD_PLAY_SFX, CITY_SFX_ITEM);
  }
  if (hp) *hp = campaign_items.hp;
}

static inline u8 stage_items_sprite(u8 last, s16 x, s16 y, u8 kind, u16 width)
{
#if defined(COAST_WORLD) || defined(WATERFALL_ROOM)
  if (y<40) return last;
#endif
  if (last >= 63 || x < -7 || x >= (s16)width || y < 0 || y >= 224) return last;
  u8 slot = last + 1;
  u16 tile = pickup_scene == FILE_STAGE1A_MMD ? STG1A_ITEM_TILE : STAGE_ITEM_TILE;
  bios_sprlist[last].next = slot;
  bios_sprlist[slot].pos_x = 128 + x;
  bios_sprlist[slot].pos_y = 128 + y;
  bios_sprlist[slot].tile = tile + kind;
  bios_sprlist[slot].width = bios_sprlist[slot].height = 0;
  bios_sprlist[slot].palette = 3;
  bios_sprlist[slot].priority = 1;
  bios_sprlist[slot].h_flip = bios_sprlist[slot].v_flip = 0;
  bios_sprlist[slot].next = 0;
  return slot;
}

static inline void stage_items_draw(u8 last, u8 room, s16 camera, s16 y_offset, u16 width)
{
  for (u8 i = 0; i < STAGE_PICKUP_COUNT; ++i) {
    const StagePickup *item = PICKUP_AT(i);
#if defined(PHASE4_WORLD) || defined(GALLERY_ROOM)
    if (!item->boxed) continue;
#endif
    if (item->room != room || (PICKUP_WORD(i) & TAKEN_BIT(i))) continue;
#ifdef SOURCE_STARS
    /* $69E2 hides bonus records until the first hit. */
    if (!drop_ticks[i] && item->kind>=12 && item->kind<=14) continue;
    if (drop_ticks[i] && drop_ticks[i]<=60 && !(drop_ticks[i]&2)) continue;
#endif
    u8 kind = item->boxed ? (drop_ticks[i] ? drop_kind[i] : ITEM_BOX) : item->kind;
    last = stage_items_sprite(last, item->x - camera - 4, item->y + y_offset - 4, kind, width);
  }
  if (pickup_fx)
    last = stage_items_sprite(last, fx_x - camera - 4, fx_y + y_offset - (16 - pickup_fx), ITEM_SPARK, width);
  if (magic_fx && pickup_scene != FILE_STAGE1A_MMD)
    stage_items_sprite(last, magic_x - camera - 4, magic_y + y_offset - (16 - magic_fx), magic_kind, width);
}

static inline u8 stage_items_attack(StageCombat *c, StageEnemy *e, u8 attack,
                                    u16 x, u16 y, u16 spawn_x, u16 spawn_y,
                                    u8 move, u8 crouch)
{
  StageAttackStyle style = {campaign_items.power, campaign_items.speed ? 12 : 18,
                            30, 8, 0, 0};
  /* Small airborne enemies in the towers and galleries inflict half a life cell. */
  if (pickup_scene==FILE_STAGE3A_MMD || pickup_scene==13 || pickup_scene==FILE_STAGE2B_MMD) style.contact_damage=3;
#if defined(KEEP_WORLD) || defined(WATERFALL_ROOM)
  style.contact_damage=3;
#endif
  if (pickup_scene>=16 && pickup_scene<=19) style.contact_damage=4;
  if (attack && stage_spell_input()) {
    u8 magic = !crouch && c->attack_cooldown <= 1 ? stage_items_cast(x + 8, y) : 0;
    attack = magic != 0;
    if (magic) {
      style.reach = magic == ITEM_THUNDER ? 128 : 62;
      style.damage = magic == ITEM_ICE ? 1 : campaign_items.power + 1;
      style.sweep = magic == ITEM_THUNDER;
      style.freeze = magic == ITEM_ICE;
    }
  }
  return stage_combat_step_tuned(c, e, attack, x, y, spawn_x, spawn_y, move, crouch, style);
}

static inline u8 stage_items_game_over(void)
{
  extern u8 next_module;
  if (campaign_items.lives) return 0;
  engine_stop_cdda();
  next_module = FILE_GAME_MMD;
  return 1;
}

#endif
