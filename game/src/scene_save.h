/* Checkpoint commands used by independently linked scene modules. */
#ifndef SCENE_SAVE_H
#define SCENE_SAVE_H

#include "shared.h"
#include "campaign_save_format.h"
#include <main/gate_arr.h>
#include <types.h>

static inline void checkpoint_begin_command(u16 command)
{
  *ga_reg_comcmd0 = command;
  while (*ga_reg_comstat0 == 0) asm("nop");
}

static inline void checkpoint_end_command(void)
{
  *ga_reg_comcmd0 = 0;
  while (*ga_reg_comstat0 != 0) asm("nop");
}

/* The title calls this after reading the active checkpoint. Scene loads
 * consume only its position, leaving the running campaign in IPX RAM. */
static inline void engine_restore_campaign(void)
{
  u8 data[INVENTORY_BYTES];
  for (u16 chunk = 0; chunk < INVENTORY_CHUNKS; ++chunk) {
    u8 *p = data + chunk * INVENTORY_CHUNK_BYTES;
    *ga_reg_comcmd1 = chunk;
    checkpoint_begin_command(CMD_READ_INVENTORY);
    inventory_write_word(p, *ga_reg_comstat1);
    inventory_write_word(p + 2, *ga_reg_comstat2);
    inventory_write_word(p + 4, *ga_reg_comstat3);
    inventory_write_word(p + 6, *ga_reg_comstat4);
    checkpoint_end_command();
  }
  *ga_reg_comcmd1 = CLOCK_CHUNK;
  checkpoint_begin_command(CMD_READ_INVENTORY);
  campaign_clock = *ga_reg_comstat1;
  checkpoint_end_command();
  if ((campaign_clock > CLOCK_START && !forest_clock_valid(campaign_clock)) || !inventory_decode(data, &campaign_items))
    campaign_items_reset();
}

/* The title marks CONTINUE in command word 4; START clears it. Consume the
 * marker once so future module loads cannot accidentally resume an old save. */
static int engine_resume_position(u16 scene, u16 *x, u16 *y)
{
  u16 marker = *ga_reg_comcmd4;
  u16 saved_scene, flags, saved_x, saved_y;
  *ga_reg_comcmd4 = 0;
  if (marker != SCENE_RESUME_MARKER) return 0;
  *ga_reg_comcmd1 = 0;
  checkpoint_begin_command(CMD_READ_SCENE);
  saved_scene = *ga_reg_comstat1;
  saved_x = *ga_reg_comstat2;
  saved_y = *ga_reg_comstat3;
  flags = *ga_reg_comstat4;
  checkpoint_end_command();
  if (saved_scene != scene || flags != 1) return 0;
  *x = saved_x;
  *y = saved_y;
  return 1;
}

static inline int engine_write_checkpoint(u16 command, u16 scene, u16 x, u16 y)
{
  u16 result;
  u8 data[INVENTORY_BYTES];
  inventory_encode(data, &campaign_items);
  for (u16 chunk = 0; chunk < INVENTORY_CHUNKS; ++chunk) {
    const u8 *p = data + chunk * INVENTORY_CHUNK_BYTES;
    *ga_reg_comcmd1 = chunk;
    *ga_reg_comcmd2 = inventory_read_word(p);
    *ga_reg_comcmd3 = inventory_read_word(p + 2);
    *ga_reg_comcmd6 = inventory_read_word(p + 4);
    *ga_reg_comcmd7 = inventory_read_word(p + 6);
    checkpoint_begin_command(CMD_STAGE_INVENTORY);
    checkpoint_end_command();
  }
  *ga_reg_comcmd1 = CLOCK_CHUNK;
  *ga_reg_comcmd2 = campaign_clock;
  checkpoint_begin_command(CMD_STAGE_INVENTORY);
  checkpoint_end_command();
  *ga_reg_comcmd1 = scene;
  *ga_reg_comcmd2 = x;
  *ga_reg_comcmd3 = y;
  checkpoint_begin_command(command);
  result = *ga_reg_comstat1;
  checkpoint_end_command();
  return result != 0;
}

/* Save the campaign and world-space top-left immediately before leaving. */
static int engine_save_position(u16 scene, u16 x, u16 y)
{
  int result = engine_write_checkpoint(CMD_WRITE_POSITION, scene, x, y);
  *ga_reg_comcmd5 = result ? 0 : SCENE_SAVE_ERROR_MARKER;
  return result;
}

/* Move directly to the next prototype scene, making its spawn the CONTINUE
 * checkpoint before the module loader changes scenes. */
static int engine_transition_scene(u16 scene, u8 module, u16 x, u16 y,
                                  u8 *next_module)
{
  int saved;
  *ga_reg_comcmd4 = 0;
  saved = engine_save_position(scene, x, y);
  if (saved) *ga_reg_comcmd4 = SCENE_RESUME_MARKER;
  *next_module = module;
  return saved;
}

#endif
