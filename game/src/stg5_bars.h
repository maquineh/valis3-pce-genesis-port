/* STG5A record 8. Frame 99 occupies the bottom eight rows of
 * a 48x16 contact area. The weapon target in this record is empty. */
static const u16 *bars;

static void load_bars(const u16 *records)
{
  bars=records;
  bios_dma_xfer_word_ram(to_vdp_addr(BAR_TILE*32),(u8 *)(records+2*BAR_COUNT),6*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
}

static void bar_contact(void)
{
  if (stage_combat.invulnerable || stage_combat.game_over) return;
  u8 low=stage_player.grounded && (bios_joy1_hold&PAD_DOWN);
  s16 center=stage_player.y+(stage_player.slide_timer?8:low?0:-8);
  s16 h=stage_player.slide_timer?16:low?22:30;
  for (u8 i=0;i<BAR_COUNT;++i) {
    s16 dy=center-bars[2*i+1];
    if (dy< -h || dy>h) continue;
    s16 dx=stage_player.x+8-bars[2*i];
    if (dx< -27 || dx>27) continue;
    stage_combat.hp=stage_combat.hp>10?stage_combat.hp-10:0;
    stage_combat.invulnerable=90;
    if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
    engine_audio_command(CMD_PLAY_SFX,CITY_SFX_HURT);
    return;
  }
}

static u8 draw_bars(u8 last,s16 cx,s16 cy)
{
  for (u8 i=0;i<BAR_COUNT;++i) {
    s16 x=bars[2*i]-24-cx,y=bars[2*i+1]-cy;
    if (x<=-48 || x>=256 || y<=-8 || y>=224) continue;
    for (u8 j=0;j<2;++j) {
      bios_sprlist[last].next=last+1;
      volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
      sat[0]=128+y;
      sat[1]=j?0x400:0xc00;
      sat[2]=0xc000|(BAR_TILE+j*4);
      sat[3]=128+x+32*j;
    }
  }
  return last;
}
