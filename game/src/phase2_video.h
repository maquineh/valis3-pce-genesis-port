#ifndef VALIS_PHASE2_VIDEO_H
#define VALIS_PHASE2_VIDEO_H

#include <main/bios.h>
#include <main/vdp.h>

static void phase2_scroll(u16 camera)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL) | VRAM_W;
  vdp_data_16 = -(camera & 511); /* 64 tiles, both halves of plane A. */
  vdp_data_16 = 0; /* The HUD on plane B is fixed. */
}

static void phase2_reveal(Palette *palette)
{
  bios_load_pal_update(palette);
  bios_vblank_wait_default();
  /* The BIOS may return after active video has started. In V28 on both
   * regions, counter values $E0–$E7 are still in vertical blank. */
  while ((vdp_hvcounter_v & 0xf8) != 0xe0) {}
  bios_vdp_disp_enable();
}

#endif
