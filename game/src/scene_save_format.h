/* Portable on-disc representation of a scene checkpoint. */
#ifndef SCENE_SAVE_FORMAT_H
#define SCENE_SAVE_FORMAT_H

#include "campaign_save_format.h"

enum { CHECKPOINT_BYTES = 64, CHECKPOINT_VERSION = 3,
       CHECKPOINT_INVENTORY_OFFSET = 12, CHECKPOINT_CLOCK_OFFSET = 60,
       CHECKPOINT_CRC_OFFSET = CHECKPOINT_BYTES - 2 };
_Static_assert(CHECKPOINT_INVENTORY_OFFSET + INVENTORY_BYTES == CHECKPOINT_CLOCK_OFFSET &&
               CHECKPOINT_CLOCK_OFFSET + 2 == CHECKPOINT_CRC_OFFSET,
               "inventory must fit in one BRAM block");

typedef struct SceneCheckpoint {
  unsigned char scene;
  unsigned char has_position;
  unsigned short x, y, sequence, clock;
  unsigned char version;
  CampaignItems items;
} SceneCheckpoint;

static unsigned short checkpoint_crc(const unsigned char *data, unsigned short length)
{
  unsigned short crc = 0xffff;
  while (length--) {
    unsigned char bit;
    crc ^= (unsigned short)*data++ << 8;
    for (bit = 0; bit < 8; ++bit)
      crc = (unsigned short)((crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1);
  }
  return crc;
}

static unsigned char checkpoint_screens(unsigned char scene)
{
  if (scene == FILE_TOWER_MMD || scene == FILE_TOWER2_MMD) return 1;
  if (scene == FILE_STAGE5A_MMD) return 12;
  if (scene == FILE_PLANETS_MMD) return 6;
  if (scene == FILE_STAGE4A_MMD || scene == FILE_STAGE4B_MMD || scene == FILE_STAGE4B2_MMD) return 12;
  if (scene == FILE_STAGE4A2_MMD) return 11;
  if (scene == FILE_STAGE4B3_MMD) return 6;
  if (scene == FILE_STAGE4C_MMD) return 16;
  if (scene == FILE_STAGE4C2_MMD) return 8;
  if (scene == FILE_STAGE4C3_MMD) return 10;
  if (scene == FILE_STAGE3B_MMD) return 15;
  if (scene == FILE_TRIAL_MMD) return 1;
  if (scene == FILE_STAGE1_MMD) return 8;
  if (scene == FILE_STAGE2_MMD) return 12;
  if (scene == FILE_STAGE2A2_MMD) return 18;
  if (scene == FILE_STAGE3A_MMD) return 15;
  if (scene == FILE_CASTLE2_MMD) return 16;
  if (scene == FILE_CASTLE3_MMD) return 1;
  if (scene == FILE_STAGE2B_MMD) return 12;
  if (scene == FILE_LAKE_MMD || scene == FILE_LAKE_CHAM_MMD) return 10;
  if (scene == FILE_STAGE1A_MMD || scene == FILE_STAGE4A_ALT_MMD) return 2;
  if (scene == FILE_STAGE2C_MMD || scene == FILE_KEEP_CHAM_MMD ||
      scene == FILE_STAGE2C_GREEN_MMD || scene == FILE_GROVE_CHAM_MMD) return 2;
  if (scene == FILE_STAGE2C_B_MMD ||
      scene == FILE_STAGE2_BOSS_MMD) return 1;
  return 0;
}

static int checkpoint_valid_position(unsigned char scene, unsigned short x, unsigned short y)
{
  if (scene == FILE_TOWER_MMD || scene == FILE_TOWER2_MMD) return x<=240 && y>=96 && y<=2496;
  if (scene == FILE_STAGE3B_MMD) return x<=3824 && y<=1984;
  if (scene == FILE_TRIAL_MMD) return x<=240 && y<=464;
  if (scene==FILE_STAGE2_MMD) return x<=3056 && y<=488;
  if (scene==FILE_STAGE2C_MMD || scene==FILE_KEEP_CHAM_MMD) return x<=464 && y<=2480;
  if (scene==FILE_STAGE2C_GREEN_MMD || scene==FILE_GROVE_CHAM_MMD) return x<=496 && y<=192;
  if (scene==FILE_STAGE2C_B_MMD) return x<=240 && y<=688;
  unsigned char screens = checkpoint_screens(scene);
  /* STAGE1A marks room-banded X values so older checkpoints remain readable. */
  if (scene == FILE_STAGE1A_MMD)
    return ((x & 0x8000) && (x & 0x7FFF) < 8192 && y < 8192) ||
           (x <= 496 && y <= 176);
  if (scene == FILE_STAGE1_MMD && y <= 223) {
    if ((x >= 2048 && x < 3576) || (x >= 8192 && x < 8448)) return 1;
    if (x >= CITY_MOVIE_MEETING && x < CITY_MOVIE_MEETING + 1551) return 1;
    if (x >= CITY_MOVIE_FALL && x < CITY_MOVIE_FALL + 581) return 1;
  }
  return screens && x <= (unsigned short)(screens * 256 - 16) && y <= (scene == FILE_STAGE1_MMD ? 223 : 176);
}

/* Buffer is one 64-byte, unprotected Sega BRAM block. v1 only saved scene. */
static int checkpoint_decode(const unsigned char *data, SceneCheckpoint *out)
{
  unsigned short crc_offset;
  if (data[0] != 'V' || data[1] != '3' || data[2] != 'S' ||
      !checkpoint_screens(data[4])) return 0;
  out->scene = data[4];
  out->version = data[3];
  out->clock = CLOCK_START;
  if (data[3] == 1) {
    if (data[5] != (unsigned char)(data[4] ^ 0xa5)) return 0;
    out->has_position = 0;
    out->x = out->y = out->sequence = 0;
    campaign_items_init(&out->items);
    return 1;
  }
  if ((data[3] != 2 && data[3] != CHECKPOINT_VERSION) || data[5] > 1) return 0;
  crc_offset = data[3] == 2 ? 12 : CHECKPOINT_CRC_OFFSET;
  if (inventory_read_word(data + crc_offset) != checkpoint_crc(data, crc_offset)) return 0;
  out->has_position = data[5];
  out->x = inventory_read_word(data + 6);
  out->y = inventory_read_word(data + 8);
  out->sequence = inventory_read_word(data + 10);
  if (out->has_position ? !checkpoint_valid_position(out->scene, out->x, out->y) : out->x || out->y)
    return 0;
  /* Old v3 records zeroed these reserved bytes. Store ticks + 1 so that
   * an expired clock survives a reboot. Legacy scripted room saves use
   * the captured TIME, since they have no elapsed gameplay history. */
  unsigned short word = data[3] == CHECKPOINT_VERSION ?
    inventory_read_word(data + CHECKPOINT_CLOCK_OFFSET) : 0;
  if (word > CLOCK_START + 1 &&
      !(out->scene==FILE_STAGE2B_MMD && forest_clock_valid(word-1))) return 0;
  if (word) out->clock = word - 1;
  else if (out->scene == FILE_STAGE1A_MMD && out->has_position &&
           (out->x & 0xf800) == 0x9000)
    out->clock = 285 * CLOCK_HZ;
  if (data[3] == CHECKPOINT_VERSION)
    return inventory_decode(data + CHECKPOINT_INVENTORY_OFFSET, &out->items);
  campaign_items_init(&out->items);
  return 1;
}

static void checkpoint_encode(unsigned char *data, const SceneCheckpoint *record)
{
  unsigned char i;
  for (i = 0; i < CHECKPOINT_BYTES; ++i) data[i] = 0;
  data[0] = 'V'; data[1] = '3'; data[2] = 'S'; data[3] = CHECKPOINT_VERSION;
  data[4] = record->scene; data[5] = record->has_position;
  inventory_write_word(data + 6, record->x);
  inventory_write_word(data + 8, record->y);
  inventory_write_word(data + 10, record->sequence);
  inventory_encode(data + CHECKPOINT_INVENTORY_OFFSET, &record->items);
  inventory_write_word(data + CHECKPOINT_CLOCK_OFFSET, record->clock + 1);
  inventory_write_word(data + CHECKPOINT_CRC_OFFSET, checkpoint_crc(data, CHECKPOINT_CRC_OFFSET));
}

/* Sequence comparison remains correct across wrap, as adjacent writes differ by 1. */
static int checkpoint_newer(unsigned short a, unsigned short b)
{
  unsigned short delta = (unsigned short)(a - b);
  return delta != 0 && delta < 0x8000;
}

#endif
