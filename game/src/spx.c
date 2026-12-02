#include "shared.h"
#include <sub/bios.h>
#include <sub/cdrom.h>
#include <sub/gate_arr.h>
#include <sub/memmap.h>
#include <system.h>
#ifdef SGDK_SCENES
#include <sub/pcm.h>
#include "stage1a_sfx_data.h"

static void pcm_reg(volatile u8 *reg, u8 value)
{
  *reg = value;
  asm volatile("nop\n\tnop\n\tnop\n\tnop" ::: "memory");
}

static void init_attack_pcm(void)
{
  pcm_reg(PCM_CDISABLE, 0xff);
  for (u16 bank = 0; bank < 2; ++bank) {
    pcm_reg(PCM_CTRL, WAVEBANK(bank));
    volatile u8 *dest = (volatile u8 *)(_PCM_RAM + 1);
    u16 start = bank * 4096;
    u16 count = sizeof(stage1a_attack_pcm) - start;
    if (count > 4096) count = 4096;
    for (u16 i = 0; i < count; ++i) dest[2*i] = stage1a_attack_pcm[start+i];
  }
  const u16 loop = sizeof(stage1a_attack_pcm) - 2;
  pcm_reg(PCM_CTRL, CHANNEL(1));
  pcm_reg(PCM_ENV, 0x9d); /* measured against the isolated retail capture */
  pcm_reg(PCM_PAN, 0xff);
  pcm_reg(PCM_FDL, 0xb6); /* 11025 Hz: $02B6 * 32552 / 2048 */
  pcm_reg(PCM_FDH, 0x02);
  pcm_reg(PCM_LSL, loop & 255);
  pcm_reg(PCM_LSH, loop >> 8);
  pcm_reg(PCM_ST, 0);
}

static void play_attack_pcm(void)
{
  pcm_reg(PCM_CDISABLE, 0xff);
  pcm_reg(PCM_CTRL, CHANNEL(1));
  pcm_reg(PCM_ST, 0);
  pcm_reg(PCM_CDISABLE, 0xfe);
}
#endif

void load_ipx();

extern void sp_fatal();

u16 cd_track_number;

#ifdef SGDK_SCENES
#include "scene_files.h"
#else
static char const * const filenames[] = {
  "IPX.MMD;1", "GAME.MMD;1", "STAGE1.MMD;1", "STAGE2.MMD;1", "STAGE2B.MMD;1",
  "STAGE3A.MMD;1", "STAGE2C.MMD;1", "STAGE2A2.MMD;1", "STAGE4A.MMD;1",
  "STAGE1A.MMD;1"};
#endif

// It's a good idea to put SPX's main in .init to ensure it's at the very start
// of the code, since we jump to where we expect it to be in memory
void main()
{
  enable_interrupts();
#ifdef SGDK_SCENES
  init_attack_pcm();
#endif
  register u16 command, param1;
  do
  {

    do
    {
      command = *ga_reg_comcmd0;
    } while (command == 0);

    if (command != *ga_reg_comcmd0)
      continue;

    param1 = *ga_reg_comcmd1;

    switch (command)
    {

      // load MMD
      case CMD_LOAD_FILE:
        if (param1 >= sizeof(filenames) / sizeof(filenames[0]))
          sp_fatal();
        wait_2m();
        /* Publish the operation only after its parameters are visible to INT2. */
        filename = filenames[param1];
        filebuff = (u8 *) WORD_RAM_2M;
        asm volatile ("" ::: "memory");
        access_op = CDROM_LOAD_CDC;
        while (access_op != CDROM_IDLE) { bios_waitvsync(); }
        if (access_op_result != CDROM_RESULT_OK)
          sp_fatal();
        grant_2m();
        break;

      // play CD audio track (0 = stop)
      case CMD_PLAY_CDDA:
        cd_track_number = param1;
        if (cd_track_number == 0)
          bios_msc_stop();
        else
          bios_msc_play1(&cd_track_number);
        break;

      case CMD_STOP_CDDA:
        bios_msc_stop();
        break;

#ifdef SGDK_SCENES
      case CMD_PLAY_SFX:
        if (param1 == 0) play_attack_pcm();
        break;
#endif

      default:
        break;
    }

    *ga_reg_comstat0 = command;
    while (*ga_reg_comcmd0 != 0) {}
    *ga_reg_comstat0 = 0;

  } while (1);
}
