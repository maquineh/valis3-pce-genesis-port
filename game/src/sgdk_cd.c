/* megadev runs the Sega CD BIOS interrupt handler, including sub-CPU INT2. */
#include "engine.h"
#include <main/bios.h>

void cd_wait_frame(void)
{
  /* The BIOS clears this flag after its IRQ has sampled both pads. A zero
   * flag returns immediately, allowing a second pad read to race the IRQ's
   * Z80 bus request. The resident callback leaves SGDK's SAT untouched. */
  bios_vblank_wait(BIOS_MASK_DO_USERCALL);
}

u8 cd_read_buttons(void)
{
  return bios_joy1_hold;
}

void cd_audio(u16 track)
{
  engine_play_cdda(track);
}

void cd_sfx(u16 effect)
{
  engine_play_sfx(effect);
}
