/* Valis III Mega CD - IPX: the kernel loaded from the boot sector.
 *
 * Responsibilities:
 *   - hook the VBLANK handler (BIOS sprite/palette update)
 *   - load the first user module (the title screen) from the CD
 *   - run the game loop / module scheduler
 */
#include "shared.h"
#ifndef SGDK_SCENES
#include "campaign_items.h"
#endif
#include <main/bios.h>
#include <main/gate_arr.h>
#include <main/io.h>
#include <main/memmap.h>
#include <main/mmd.h>
#include <system.h>
#include <types.h>

#ifdef SGDK_SCENES
u8 next_module;
#else
extern u8 next_module;
#endif

void vblank_user(void)
{
#ifndef SGDK_SCENES
  bios_copy_sprlist();
#endif
}

void main(void)
{
  *bios_vblank_user = vblank_user;
#ifndef SGDK_SCENES

  /* font is used for debug text only; draw via our own engine */
  bios_load_font_defaults();
  bios_palette[1] = 0xEEE;
  bios_vdp_update_flags |= BIOS_MASK_COPY_PALETTE;
  campaign_items_reset();
#endif
  next_module = FILE_GAME_MMD;
  enable_interrupts();

  for (;;)
  {
    /* STG1A executes from Word RAM. Cache the two extra sprite sets in
     * unused main RAM below its BSS ($FFC000) before loading that module. */
    if (next_module == FILE_STAGE1A_MMD) {
      grant_2m();
      *ga_reg_comcmd1 = FILE_PARTY_BIN;
      *ga_reg_comcmd0 = CMD_LOAD_FILE;
      while (!*ga_reg_comstat0) asm("nop");
      *ga_reg_comcmd0 = 0;
      while (*ga_reg_comstat0) asm("nop");
      wait_2m();
      const volatile u16 *src=(const volatile u16 *)WORD_RAM;
      volatile u16 *dst=(volatile u16 *)PARTY_RAM;
      for (u16 i=0;i<PARTY_BYTES/2;++i) dst[i]=src[i];
    }
    /* give the Sub CPU Word RAM so it can read our module */
    grant_2m();

    *ga_reg_comcmd1 = next_module;
    *ga_reg_comcmd0 = CMD_LOAD_FILE;

    do
    {
      asm("nop");
    } while (*ga_reg_comstat0 == 0);

    *ga_reg_comcmd0 = 0;

    do
    {
      asm("nop");
    } while (*ga_reg_comstat0 != 0);

    wait_2m();

    /* the module is now in 2M Word RAM; run its main() */
    void (*mmd_main)() = init_mmd();
    asm("call_mmd:");
    mmd_main();

#ifndef SGDK_SCENES
    bios_clear_tables();
#endif
  }
}
