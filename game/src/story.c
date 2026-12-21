#include "engine.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/vdp.h>
#include "story_english.h"
#include "story_font.h"

extern u8 next_module;

/* The packer uses a rolling LZ4 dictionary shared by successive updates. */
static u16 history_words[48128 / 2];
/* Tile patterns stream into unreferenced slots. Keep the next visible
 * name table and CRAM image in main RAM until a single vertical blank. */
static u16 next_map[32*28], next_cram[64];
static u16 used,pan;
static u16 last_timer;
static u32 elapsed;
static u8 skip_requested;

/* The movie uses tiles 0..1279 and plane A at $C000. The H32 window
 * has its own map, so clearing a caption reveals the latest frame. */
#define CAPTION_TILE 1280
#define CAPTION_MAP 0xb000
#define TENTH_TICKS 3255UL
/* CD-DA starts about 0.4 s after the play command on Genesis Plus GX. */
#define CD_LEAD_IN (4 * TENTH_TICKS)

static void caption_init(void)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_16 = VDP_REG_WIN_ADDR | (CAPTION_MAP >> 10);
  vdp_ctrl_32 = to_vdp_addr(CAPTION_TILE * 32) | VRAM_W;
  for (u16 i = 0; i < sizeof(caption_font) / 8; ++i) {
    for (u16 y = 0; y < 8; ++y) {
      u8 row = caption_font[i][y];
      u32 pixels = 0;
      for (u8 mask = 16; mask; mask >>= 1)
        pixels = (pixels << 4) | ((row & mask) ? 15 : 0);
      vdp_data_32 = pixels << 8;
    }
  }
}

static void caption_row(u16 row, const char *s, u16 len)
{
  if (len > 32) len = 32;
  u16 left = (32 - len) / 2;
  vdp_ctrl_32 = to_vdp_addr(CAPTION_MAP + row * 64) | VRAM_W;
  for (u16 x = 0; x < 32; ++x) {
    u16 cell = 0x6000 | CAPTION_TILE;
    if (x >= left && x < left + len)
      cell = 0x6000 | (CAPTION_TILE + s[x-left] - ' ');
    vdp_data_16 = cell;
  }
}

static u16 line_size(const char *s)
{
  u16 n = 0;
  while (s[n] && s[n] != '\n') ++n;
  return n;
}

static void caption_step(const StoryCue **cue, const char **visible, u16 spacing)
{
  /* Use the CD clock even on still frames and across Word RAM refills. */
  u32 time = elapsed > CD_LEAD_IN ? elapsed - CD_LEAD_IN : 0;
  while ((*cue)->text && time >= (*cue)->end * TENTH_TICKS) ++*cue;
  const char *text = time >= (*cue)->start * TENTH_TICKS ? (*cue)->text : 0;
  if (text == *visible) return;
  /* Do not change the window while the beam is reading its rows. */
  while ((u8)(vdp_hvcounter_v-160)<64) {}
  *visible = text;
  if (!text) {
    vdp_ctrl_16 = VDP_REG_WIN_VPOS;
    return;
  }
  u16 n = line_size(text);
  u16 top = 28 - (text[n] ? 2*spacing : spacing);
  caption_row(top, text, n);
  if (text[n]) {
    text += n + 1;
    caption_row(28-spacing, text, line_size(text));
  }
  vdp_ctrl_16 = VDP_REG_WIN_VPOS | 0x80 | top;
}

static void update_time(void)
{
  /* The BIOS can replace the edge flag before a block finishes. */
  if (bios_joy1_hit & PAD_START) skip_requested=1;
  u16 now = *ga_reg_stopwatch;
  elapsed += (now - last_timer) & 0xfff;
  last_timer = now;
}

static u16 run_length(u16 nibble, const u8 **src)
{
  u16 length = nibble;
  if (length == 15) {
    u8 n;
    do { n = *(*src)++; length += n; } while (n == 255);
  }
  return length;
}

static const u16 *unpack(const u8 *src, u16 size)
{
  u8 *history = (u8 *)history_words;
  if ((u32)used + size > sizeof(history_words)) {
    /* The regions are disjoint whenever a block (at most 4096 bytes) wraps. */
    const u16 *tail = history_words + (used - 16384) / 2;
    for (u16 i = 0; i < 8192; ++i) history_words[i] = tail[i];
    used = 16384;
  }
  u8 *start = history + used, *out = start;
  used += size;
  while (out < history + used) {
    u8 token = *src++;
    u16 literals = run_length(token >> 4, &src);
    while (literals--) *out++ = *src++;
    if (out == history + used) break;
    /* The LZ4 distance may be odd-aligned. A merged MOVE.W traps on 68000. */
    const volatile u8 *bytes = src;
    u16 distance = bytes[0] | ((u16)bytes[1] << 8);
    src += 2;
    u16 matches = 4 + run_length(token & 15, &src);
    const u8 *copy = out - distance;
    while (matches--) *out++ = *copy++;
  }
  return (const u16 *)start;
}

static void upload(const u16 *data, u16 words)
{
  const u16 *end = data + words;
  disable_interrupts();
  while (data < end) {
    u16 address = *data++, count = *data++;
    if (address == 0xffff) {
      pan=data[0]&7;
      next_cram[0]=0;
      for (u16 i=1;i<count;++i)
        next_cram[i]=i==63 && !data[i] && next_module!=FILE_ENDING_LAST ? 0xeee : data[i];
    } else if (address>=0xc000) {
      u16 *dest=next_map+((address-0xc000)>>1);
      for (u16 i=0;i<count;++i) dest[i]=data[i];
    } else if (count < 16) {
      vdp_ctrl_32 = to_vdp_addr(address) | VRAM_W;
      for (u16 i = 0; i < count; ++i) vdp_data_16 = data[i];
    } else {
      bios_dma_xfer(to_vdp_addr(address), (const u8 *)data, count);
      asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    }
    data += count;
  }
  enable_interrupts();
}

static void present(void)
{
  /* In H32 the 1792-byte table and 128-byte palette fit in VBlank.
   * Poll the counter because a BIOS wait can return during active video. */
  while ((vdp_hvcounter_v & 0xfc) != 0xe0) {}
  disable_interrupts();
  bios_dma_xfer(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA),(const u8 *)next_map,896);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=pan;
  vdp_ctrl_32=CRAM_W;
  for (u16 i=0;i<64;++i) vdp_data_16=next_cram[i];
  enable_interrupts();

}

void main(void)
{
  static const vdp_reg regs[] = {
    VDP_REG_MODE4, VDP_REG_PL_SIZE | VDP_PL_W32 | VDP_PL_H32,
    VDP_REG_WIN_HPOS, VDP_REG_WIN_VPOS, 0
  };
  const u16 *page = (const u16 *)(WORD_RAM + STORY_OFFSET);
  const u16 track = page[0];
#ifdef MIDDLE_ACTS
  const StoryCue *cue = middle_chapters[track-13];
#else
  const StoryCue *cue = track>=18?ending_chapters[track-18]:chapters[track-6];
#endif
  /* Some cuts leave only 16 black lines. Keep both text rows
   * inside the letterbox and use a single cell for one-line cues. */
  const u16 spacing = track==8 || track==10 || track==12 || track>=18 ? 1 : 2;
  const char *visible = 0;
  const u16 *record = page + 3;
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  bios_clear_vram();
  elapsed = used = 0;
  for (u16 i=0;i<896;++i) next_map[i]=0;
  caption_init();
  /* Movie tile zero changes during playback. Use the space glyph in
   * the window gutters, including the rows between and below lines. */
  for (u16 row = 24; row < 28; ++row) caption_row(row, "", 0);
  bios_sprlist[0].pos_y = 0;
  bios_sprlist[0].next = 0;
  u8 revealed = 0;
  engine_audio_command(CMD_PLAY_ONCE, track);
  last_timer = *ga_reg_stopwatch;
  skip_requested=0;
  u8 skip = 0;
  for (;;) {
    u16 tick = *record++, blocks = *record++;
    /* The PCE frame lasts about 544 stopwatch ticks (59.83 Hz). */
    u32 deadline = (u32)tick * 544;
    u16 has_frame=blocks;
    if (blocks == 0xffff) {
      grant_2m();
      engine_audio_command(CMD_STORY_REFILL, 0);
      wait_2m();
      record = page;
      update_time();
      continue;
    }
    while (blocks) {
      --blocks;
      u16 compressed = *record++, size = *record++;
      const u16 *data = unpack((const u8 *)record, size);
      update_time();
      upload(data, size / 2);
      update_time();
      /* Dense sequences (notably track 9) can run for seconds without
       * entering the deadline wait. Keep subtitles live while decoding. */
      caption_step(&cue, &visible, spacing);
      if (revealed && skip_requested) { skip=1; break; }
      record += (compressed + 1) / 2;
    }
    /* Decode ahead of the deadline while the previous frame stays intact. */
    while (!skip && elapsed < deadline) {
      bios_vblank_wait_default();
      update_time();
      caption_step(&cue,&visible,spacing);
      if (skip_requested) { skip=1; break; }
    }
    if (skip || !has_frame) break;
    present();
    if (!revealed) {
      bios_vdp_disp_enable();
      revealed=1;
    }
    /* PAL V28 reports $E0 twice in one blank. Wait for active video before
     * allowing another presentation, even when the next change is CRAM-only. */
    while ((u8)(vdp_hvcounter_v-8) >= 0xc0) {}
    update_time();
  }
  engine_stop_cdda();
  if (!skip && next_module == FILE_ENDING_LAST) {
    do { bios_vblank_wait_default(); } while (!(bios_joy1_hit & PAD_START));
  }
  bios_vdp_disp_disable();
  if (next_module==FILE_ACT2) next_module=FILE_STAGE3A_MMD;
  else if (next_module==FILE_ACT4) next_module=FILE_TOWER_MMD;
  else if (next_module>=FILE_ACT3) {
    if (skip || next_module==FILE_ACT4-1) next_module=FILE_STAGE4A_MMD;
    else ++next_module;
  } else if (next_module>=FILE_ENDING_FIRST) {
    if (skip || next_module==FILE_ENDING_LAST) next_module=FILE_GAME_MMD;
    else ++next_module;
  } else if (next_module == FILE_STORY_LAST) next_module = FILE_STAGE2_MMD;
  else if (skip || next_module == FILE_STORY_LAST - 1) next_module = FILE_STAGE1_MMD;
  else ++next_module;
}
