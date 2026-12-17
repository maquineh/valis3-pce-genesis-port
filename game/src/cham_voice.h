#include <sub/pcm.h>

extern const u8 city_cham_voice[], city_cham_voice_end[];

static void prepare_city_voice(void)
{
  static u8 uploaded;
  if (uploaded) return;
  const u8 *p = city_cham_voice;
  /* The packed city effects occupy the first CITY_SFX_BANKS banks. */
  u16 bank = CITY_SFX_BANKS;
  while (p < city_cham_voice_end) {
    *PCM_CTRL = WAVEBANK(bank++);
    volatile u8 *dest = (volatile u8 *)(_PCM_RAM + 1);
    for (u16 i=0; i<4096 && p<city_cham_voice_end; ++i) {
      *dest = *p++;
      dest += 2;
    }
  }
  uploaded=1;
}

static void play_city_voice(u16 scream)
{
  /* 32,552 Hz clock. Request at 8820 Hz and scream at 7350 Hz. */
  const u16 pitch=scream?462:555;
  const u16 base=(u16)(CITY_SFX_BANKS*CITY_SFX_BANK_BYTES);
  const u16 start=base+(scream?32000:0);
  const u16 silence=base+(scream?city_cham_voice_end-city_cham_voice:32000)-2;
  *PCM_CDISABLE=0xff;
  *PCM_CTRL=CHANNEL(1);
  /* The sustained vowel has more energy than the spoken line. */
  *PCM_ENV=scream?0xa8:0xff;
  *PCM_PAN=0xff;
  *PCM_FDL=(u8)pitch;
  *PCM_FDH=pitch>>8;
  *PCM_LSL=(u8)silence;
  *PCM_LSH=silence>>8;
  *PCM_ST=start>>8;
  *PCM_CDISABLE=0xfc;
}
