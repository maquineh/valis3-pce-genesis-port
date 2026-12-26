/* STG2A $24A0 is in half pixels per update. StagePhysics uses quarters.
 * Preserve the incoming speed, skip zero at the apex and round down. */
static s16 hurt_vertical(StagePhysics *p)
{
  if (p->vy<20) p->vy+=2;
  if (p->vy>20) p->vy=20;
  if (!p->vy) p->vy=2;
  return p->vy>>2;
}

/* Keep the SAT ($B800) and horizontal scroll table ($BC00) clear.
 * Split the 72 tiles across gaps in the two modules' actor banks. */
extern const u8 stage2_hurt[];
#ifdef COAST_WORLD
#define HURT_LAST 924
#else
#define HURT_LAST 1400
#endif
static void hurt_load(void)
{
  bios_dma_xfer_word_ram(to_vdp_addr(992*32),(u8 *)stage2_hurt,24*16);
  bios_dma_xfer_word_ram(to_vdp_addr(1456*32),(u8 *)stage2_hurt+24*32,16*16);
  bios_dma_xfer_word_ram(to_vdp_addr(HURT_LAST*32),(u8 *)stage2_hurt+40*32,32*16);
}

static void hurt_draw(s16 center,s16 feet,u8 flip,u8 ticks)
{
  /* $246E = 25,23,22,8 for 6,6,6,12 updates. SAT alternates in pairs. */
  u8 age=31-ticks;
  u16 tile=age<6?992:age<12?1456:age<18?HURT_LAST:HURT_LAST+16;
  u8 tall=age<6;
  for (u8 i=0;i<=tall;++i) {
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[i];
    sat[0]=(age&2)?128+feet-(tall?48:32)+32*i:0;
    sat[1]=i?0x0d04:(tall?0x0f01:0x0f04);
    sat[2]=0xe000|(flip?0x800:0)|(tile+16*i);
    sat[3]=128+center-16;
  }
}
