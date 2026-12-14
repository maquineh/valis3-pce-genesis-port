/* Big-endian inventory payload used by the checkpoint and CPU mailbox. */
#ifndef CAMPAIGN_SAVE_FORMAT_H
#define CAMPAIGN_SAVE_FORMAT_H

#include "campaign_items.h"

enum { INVENTORY_BYTES = 48, INVENTORY_CHUNK_BYTES = 8,
       INVENTORY_CHUNKS = INVENTORY_BYTES / INVENTORY_CHUNK_BYTES,
       CLOCK_CHUNK = INVENTORY_CHUNKS, CAMPAIGN_CHUNKS = CLOCK_CHUNK + 1 };

static inline unsigned short inventory_read_word(const unsigned char *p)
{
  return (unsigned short)((p[0] << 8) | p[1]);
}

static inline void inventory_write_word(unsigned char *p, unsigned short value)
{
  p[0] = (unsigned char)(value >> 8);
  p[1] = (unsigned char)value;
}

static inline void inventory_encode(unsigned char *p, const CampaignItems *items)
{
  p[0] = items->hp;
  p[1] = items->mana;
  p[2] = items->power;
  p[3] = items->speed;
  p[4] = items->magic;
  p[5] = items->lives;
  for (unsigned char i = 0; i <= FILE_STAGE2_BOSS_MMD; ++i)
    inventory_write_word(p + 6 + i * 2, items->collected[i]);
}

static inline int inventory_decode(const unsigned char *p, CampaignItems *items)
{
  if (p[0] > ITEM_HP_MAX || p[1] > ITEM_MP_MAX || p[2] < 1 || p[2] > ITEM_POWER_MAX ||
      p[3] > 1 || (p[4] != ITEM_NO_MAGIC && (p[4] < ITEM_FIRE || p[4] > ITEM_THUNDER)) ||
      p[5] > ITEM_LIVES_MAX || (!p[5] && p[0])) return 0;
  items->hp = p[0];
  items->mana = p[1];
  items->power = p[2];
  items->speed = p[3];
  items->magic = p[4];
  items->lives = p[5];
  for (unsigned char i = 0; i <= FILE_STAGE2_BOSS_MMD; ++i)
    items->collected[i] = inventory_read_word(p + 6 + i * 2);
  return 1;
}

#endif
