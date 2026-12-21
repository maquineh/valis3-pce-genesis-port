/* Coast encounter. Plane A is stationary while the pages are visible. */
#define GUARD_TILE (ENEMY_TILE + 48)
#define GUARD_WORDS 1200
extern const u16 res_coast_meeting[];
extern const u8 res_coast_end[];
static u16 intro_palette[65];
static u8 guard_waiting;
static u16 guard_age;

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

static void guard_draw(u8 tired)
{
  u8 pose = tired ? 2 : ((guard_age++ >> 5) & 1);
  draw_actor(4, GUARD_TILE + pose*30, 169-camera_x, 136, 48,40,2,0,1,7);
}

static void guard_page(u8 page)
{
  const u16 *map = res_coast_meeting + page*300;
  for (u8 row=0; row<10; ++row) {
    vdp_ctrl_32 = to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA + (6+row)*128 + 2) | VRAM_W;
    for (u8 col=0; col<30; ++col)
      vdp_data_16 = 0xc000 | (GUARD_TILE + 90 + *map++);
  }
}

static void guard_begin(void)
{
  static const u16 green[16] = {
    0,0x220,0x042,0x082,0x4c6,0x48c,0x8ae,0x244,
    0x4ce,0xaaa,0x422,0x644,0x006,0x02e,0,0xeee
  };
  /* CONTINUE can land partway through the approach, including mid-jump. */
  guard_waiting = !wide && stage_player.x < 120;
  guard_age = 0;
  if (!guard_waiting) return;
  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(GUARD_TILE)),
    (u8 *)(res_coast_meeting + GUARD_WORDS),
    ((u32)res_coast_end - (u32)res_coast_meeting)/2 - GUARD_WORDS);
  for (u8 i=0; i<65; ++i) intro_palette[i] = ((u16 *)res_stage2_state_pal)[i];
  for (u8 i=0; i<16; ++i) intro_palette[33+i] = green[i];
}
