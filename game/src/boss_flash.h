#ifndef VALIS_BOSS_FLASH_H
#define VALIS_BOSS_FLASH_H
#include "md_boss_colors.h"

/* One VBlank of delay, then 100 ms of color as in the USA captures.
 * Count displayed frames independently of AI, invulnerability and PAL substeps. */
#ifdef VALIS3_PAL
enum { BOSS_COLOR_FRAMES = 5 };
#else
enum { BOSS_COLOR_FRAMES = 6 };
#endif
static u8 boss_color_ticks;

static inline void boss_color_hit(void)
{
  boss_color_ticks = BOSS_COLOR_FRAMES + 1;
}

static inline u8 boss_color_step(void)
{
  if (!boss_color_ticks) return 0;
  return boss_color_ticks-- <= BOSS_COLOR_FRAMES;
}

static inline void boss_set_colors(u16 base, const u16 *colors)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(base+2) | CRAM_W;
  for (u8 i=1; i<16; ++i) vdp_data_16=colors[i];
}
#endif
