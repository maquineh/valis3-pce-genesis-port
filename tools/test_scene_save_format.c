/* Host checks for the exact checkpoint format used on the Mega CD. */
#include "../game/src/scene_save_format.h"

int main(void)
{
  unsigned char data[CHECKPOINT_BYTES];
  unsigned char legacy[CHECKPOINT_BYTES] = { 'V', '3', 'S', 1, FILE_STAGE2_MMD,
                                             FILE_STAGE2_MMD ^ 0xa5 };
  unsigned char position_only[CHECKPOINT_BYTES] = { 'V', '3', 'S', 2, FILE_STAGE2B_MMD,
                                                    1, 1, 24, 0, 128, 0, 42 };
  static const unsigned char crc_sample[] = "123456789";
  SceneCheckpoint input = { .scene = FILE_STAGE2B_MMD, .has_position = 1,
                            .x = 280, .y = 128, .sequence = 42, .version = CHECKPOINT_VERSION,
                            .clock = 17055, .items = { 14, 18, 3, 1, ITEM_THUNDER, 5, {0} } };
  SceneCheckpoint decoded;
  unsigned char i;
  if (checkpoint_crc(crc_sample, 9) != 0x29b1) return 1;
  input.items.collected[FILE_STAGE1_MMD] = 0xa005;
  input.items.collected[FILE_STAGE2_BOSS_MMD] = 4;
  checkpoint_encode(data, &input);
  if (!checkpoint_decode(data, &decoded) || decoded.scene != input.scene ||
      decoded.clock != input.clock || decoded.x != input.x || decoded.y != input.y ||
      decoded.sequence != input.sequence || !decoded.has_position ||
      decoded.version != CHECKPOINT_VERSION || decoded.items.hp != 14 || decoded.items.mana != 18 ||
      decoded.items.power != 3 || decoded.items.speed != 1 || decoded.items.magic != ITEM_THUNDER ||
      decoded.items.lives != 5 || decoded.items.collected[FILE_STAGE1_MMD] != 0xa005 ||
      decoded.items.collected[FILE_STAGE2_BOSS_MMD] != 4) return 2;
  for (i = 0; i < CHECKPOINT_BYTES; ++i) {
    unsigned char bit;
    for (bit = 1; bit; bit <<= 1) {
      data[i] ^= bit;
      if (checkpoint_decode(data, &decoded)) return 3;
      data[i] ^= bit;
    }
  }
  if (!checkpoint_decode(legacy, &decoded) || decoded.version != 1 || decoded.clock != CLOCK_START ||
      decoded.has_position || decoded.scene != FILE_STAGE2_MMD) return 4;
  legacy[5] ^= 1;
  if (checkpoint_decode(legacy, &decoded)) return 5;
  input.x = 3057; /* Twelve screens, minus the 16-pixel body. */
  checkpoint_encode(data, &input);
  if (checkpoint_decode(data, &decoded)) return 6;
  input.x = 3056; input.y = 177;
  checkpoint_encode(data, &input);
  if (checkpoint_decode(data, &decoded)) return 7;
  input.has_position = 0; input.x = input.y = 0;
  checkpoint_encode(data, &input);
  if (!checkpoint_decode(data, &decoded) || decoded.has_position) return 8;
  if (!checkpoint_newer(0, 65535) || checkpoint_newer(65535, 0) ||
      checkpoint_newer(2, 2)) return 9;
  inventory_write_word(position_only + 12, checkpoint_crc(position_only, 12));
  if (!checkpoint_decode(position_only, &decoded) || decoded.version != 2 || decoded.clock != CLOCK_START ||
      decoded.x != 280 || decoded.y != 128 || decoded.sequence != 42 ||
      decoded.items.power != 1 || decoded.items.hp != ITEM_HP_MAX ||
      decoded.items.lives != ITEM_LIVES_START || decoded.items.magic != ITEM_NO_MAGIC) return 10;
  for (i = 0; i <= FILE_STAGE2_BOSS_MMD; ++i)
    if (decoded.items.collected[i]) return 11;
  input.clock = 0;
  checkpoint_encode(data, &input);
  if (!checkpoint_decode(data, &decoded) || decoded.clock) return 13;
  inventory_write_word(data + 60, 0);
  inventory_write_word(data + 62, checkpoint_crc(data, 62));
  if (!checkpoint_decode(data, &decoded) || decoded.clock != CLOCK_START ||
      decoded.items.collected[FILE_STAGE1_MMD] != 0xa005) return 14;
  data[4] = FILE_STAGE1A_MMD;
  data[5] = 1;
  inventory_write_word(data + 6, 0x90a0);
  inventory_write_word(data + 62, checkpoint_crc(data, 62));
  if (!checkpoint_decode(data, &decoded) || decoded.clock != 285 * CLOCK_HZ) return 15;
  inventory_write_word(data + 60, CLOCK_START + 2);
  inventory_write_word(data + 62, checkpoint_crc(data, 62));
  if (checkpoint_decode(data, &decoded)) return 16;
  input.items.lives = ITEM_LIVES_MAX + 1;
  checkpoint_encode(data, &input);
  if (checkpoint_decode(data, &decoded)) return 12;
  input.items.lives = 3;
  input.scene = FILE_STAGE2B_MMD;
  input.has_position = 1;
  input.x = 32;
  input.y = 128;
  input.clock = FOREST_CLOCK_TAG;
  checkpoint_encode(data, &input);
  if (!checkpoint_decode(data, &decoded) || decoded.clock != input.clock) return 17;
  input.clock += FOREST_CLOCK_START;
  checkpoint_encode(data, &input);
  if (!checkpoint_decode(data, &decoded) || decoded.clock != input.clock) return 18;
  ++input.clock;
  checkpoint_encode(data, &input);
  if (checkpoint_decode(data, &decoded)) return 19;
  --input.clock;
  input.scene = FILE_STAGE2_MMD;
  checkpoint_encode(data, &input);
  if (checkpoint_decode(data, &decoded)) return 20;
  return 0;
}
