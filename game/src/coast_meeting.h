/* Coast encounter. Plane A is stationary while the pages are visible. */
#define GUARD_TILE ASCENT_TILE
#define GUARD_WORDS 1800
extern const u16 res_coast_meeting[];
extern const u8 res_coast_end[];
static u16 intro_palette[65];
static u8 guard_waiting, lower_spoken, wounded_visible;


static void coast_scroll(u16 lift)
{
  /* Mode 3 cell scroll. Keep each island entirely inside one band. */
  /* Reveal the five rows above the water as the route climbs. */
  u16 rise = camera_x <= 96 ? 0 : (camera_x - 96) >> 2;
  if (rise > 40) rise = 40;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = VSRAM_W;
  vdp_data_16 = wide?(camera_y&255):-lift;
  vdp_data_16 = -rise;
  vdp_ctrl_16 = VDP_REG_MODE3 | 2;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 32;
  vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL) | VRAM_W;
  for (u8 row=0; row<28; ++row) vdp_data_16 = -(camera_x & 511);
  vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL+2) | VRAM_W;
  for (u8 row=0; row<28; ++row)
    vdp_data_16 = -((row < 9 + (rise >> 3) ? camera_x >> 2 : camera_x) & 511);
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
}

/* Tiles 640..785 hold the cliffs. Keep the resting pose in the remaining
 * space before the plants at 816, using the field's existing palette. */
#define COAST_WOUNDED 786
static void wounded_load(void)
{
  static const u8 ink[16]={0,1,2,3,4,5,6,10,11,12,8,7,8,13,14,15};
  const u8 *src=(const u8 *)(res_coast_meeting+GUARD_WORDS);
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(COAST_WOUNDED*32)|VRAM_W;
  for (u16 i=0;i<30*32;i+=2) {
    u8 a=src[i],b=src[i+1];
    vdp_data_16=(ink[a>>4]<<12)|(ink[a&15]<<8)|(ink[b>>4]<<4)|ink[b&15];
  }
}

static u8 wounded_draw(u8 last)
{
  /* STG2A object records 4 and 5 (kind $0f), in 16px cells.
   * SAT origin is 20px left of the anchor, feet one cell below it. */
  static const u16 spots[][2]={{432,336},{2560,320}};
  u8 visible=0;
  for (u8 i=0;i<2 && last<=55;++i) {
    s16 x=spots[i][0]-20-camera_x,y=spots[i][1]-40-camera_y;
    if (x<=-48 || x>=256 || y<=0 || y>=224) continue;
    visible=1;
    bios_sprlist[last].next=last+1;
    draw_actor(last+1,COAST_WOUNDED,x,y,48,40,2,0,1,last+4);
    last+=4;
  }
  /* Share the three green entries on line 2 with the coast enemies. */
  if (visible!=wounded_visible) {
    const u16 *pal=(const u16 *)(res_stage2_state_pal+2);
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    vdp_ctrl_32=to_vdp_addr(42*2)|CRAM_W;
    vdp_data_16=visible?0x0a6:pal[42];
    vdp_data_16=visible?0x080:pal[43];
    vdp_data_16=visible?0x020:pal[44];
    wounded_visible=visible;
  }
  return last;
}

static void guard_page(u8 page)
{
  const u16 *map = res_coast_meeting + page*300;
  for (u8 row=0; row<10; ++row) {
    vdp_ctrl_32 = to_vdp_addr(COAST_WINDOW + (6+row)*64 + 2) | VRAM_W;
    for (u8 col=0; col<30; ++col)
      vdp_data_16 = 0xc000 | (GUARD_TILE + 30 + *map++);
  }
}

static void guard_begin(void)
{
  static const u16 green[16] = {
    0,0x048,0x26e,0x00a,0x004,0x0ac,0x6ae,0x0a6,
    0x080,0x020,0x668,0xaac,0x88a,0x444,0,0xeee
  };
  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(GUARD_TILE)),
    (u8 *)(res_coast_meeting + GUARD_WORDS),
    ((u32)res_coast_end - (u32)res_coast_meeting)/2 - GUARD_WORDS);
  for (u8 i=0; i<65; ++i) intro_palette[i] = ((u16 *)res_stage2_state_pal)[i];
  for (u8 i=0; i<16; ++i) intro_palette[33+i] = green[i];
}
