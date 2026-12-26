#ifndef VALIS_CAMPAIGN_ITEMS_H
#define VALIS_CAMPAIGN_ITEMS_H

#include "shared.h"

enum PickupKind {
  ITEM_HEAL, ITEM_RECOVER, ITEM_SMALL_MP, ITEM_LARGE_MP, ITEM_POWER,
  ITEM_SPEED, ITEM_1UP, ITEM_FIRE, ITEM_ICE, ITEM_THUNDER,
  ITEM_BOX, ITEM_SPARK, ITEM_HALF_MP, ITEM_TILE_COUNT, ITEM_NO_MAGIC = 255
};
enum { ITEM_HP_MAX = 24, ITEM_MP_MAX = 24, ITEM_POWER_MAX = 3,
       ITEM_LIVES_START = 3, ITEM_LIVES_MAX = 6, ITEM_DROP_TICKS = 180 };

typedef struct {
  unsigned char hp, mana, power, speed, magic, lives;
  unsigned short collected[FILE_STAGE2_BOSS_MMD + 1];
} CampaignItems;

/* The IPX owns this block for the duration of the current game. */
_Static_assert(sizeof(CampaignItems) == 48, "IPX campaign storage size");
extern CampaignItems campaign_items;
/* Remaining 60 Hz source updates, independent of PAL display cadence. */
enum { CLOCK_HZ = 60, CLOCK_START = 300 * CLOCK_HZ };
/* Older forest saves carried the previous scene's clock. */
enum { FOREST_CLOCK_TAG=0x8000, FOREST_CLOCK_START=400*CLOCK_HZ };
static inline int forest_clock_valid(unsigned short value)
{
  return value>=FOREST_CLOCK_TAG && value<=FOREST_CLOCK_TAG+FOREST_CLOCK_START;
}
extern unsigned short campaign_clock;
extern const unsigned short city_item_bin[];

/* Mana begins at offset 1. Keep these stores byte-sized on the 68000,
 * including when this call is inlined into a respawn. */
static inline void campaign_reset_power(volatile CampaignItems *items)
{
  items->power = 1;
  items->speed = items->mana = 0;
  items->magic = ITEM_NO_MAGIC;
}

static inline void campaign_items_init(CampaignItems *items)
{
  items->hp = ITEM_HP_MAX;
  items->lives = ITEM_LIVES_START;
  campaign_reset_power(items);
  for (unsigned char i = 0; i <= FILE_STAGE2_BOSS_MMD; ++i) items->collected[i] = 0;
}

static inline void campaign_items_reset(void)
{
  campaign_items_init(&campaign_items);
  campaign_clock = CLOCK_START;
}

static inline unsigned char campaign_lose_life(void)
{
  if (campaign_items.lives) --campaign_items.lives;
  campaign_clock = CLOCK_START;
  campaign_reset_power(&campaign_items);
  campaign_items.hp = campaign_items.lives ? ITEM_HP_MAX : 0;
  return campaign_items.lives;
}

static inline unsigned char item_capped_add(unsigned char value, unsigned char amount,
                                            unsigned char limit)
{
  value += amount;
  return value < limit ? value : limit;
}

static inline unsigned char item_box_contents(unsigned char kind, unsigned char power)
{
  return kind == ITEM_POWER && power == ITEM_POWER_MAX ? ITEM_SMALL_MP : kind;
}

static inline unsigned char item_spell_cost(unsigned char magic)
{
  return magic == ITEM_FIRE ? 4 : magic == ITEM_ICE ? 3 : 6;
}

static inline void apply_pickup(unsigned char kind, unsigned char *hp, unsigned char *mana,
                                unsigned char *power, unsigned char *speed,
                                unsigned char *magic, unsigned char *lives)
{
  switch (kind) {
    case ITEM_HEAL: *hp = item_capped_add(*hp, 4, ITEM_HP_MAX); break;
    case ITEM_RECOVER: *hp = item_capped_add(*hp, 16, ITEM_HP_MAX); break;
    case ITEM_SMALL_MP: *mana = item_capped_add(*mana, 2, ITEM_MP_MAX); break;
    case ITEM_LARGE_MP: *mana = item_capped_add(*mana, 8, ITEM_MP_MAX); break;
    case ITEM_POWER: *power = item_capped_add(*power, 1, ITEM_POWER_MAX); break;
    case ITEM_SPEED: *speed = 1; break;
    case ITEM_1UP: *lives = item_capped_add(*lives, 1, ITEM_LIVES_MAX); break;
    case ITEM_FIRE: case ITEM_ICE: case ITEM_THUNDER: *magic = kind; break;
  }
}

#endif
