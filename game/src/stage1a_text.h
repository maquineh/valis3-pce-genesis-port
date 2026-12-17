/* A 28 by 10 cell inset on the stopped playfield. Keep the HUD, the
 * margins, and the actors below it visible. Glyph pairs are 8x16. */
#include "story_font.h"
static u8 story_skip;
static u16 box_under[10][28];

#ifdef VALIS3_PAL
/* Exact unsigned n/6 for 16-bit n, using a 68000 multiply. The module
 * has no compiler runtime for the promoted 32-bit division. */
static u16 story_sixths(u16 n)
{
  return ((u32)n*43691u)>>18;
}
#endif

static void box_put(u16 address,u16 value)
{
  vdp_ctrl_32=to_vdp_addr(address)|VRAM_W;
  vdp_data_16=value;
}

/* The low four nibbles select background, shadow, midtone and white
 * from a palette already present in the room. */
static __attribute__((noinline)) void dialogue_box(u16 addr,u16 tile,u16 colors,const char *text,
                         u16 ticks,u8 more)
{
  static u8 glyph[96];
  for (u8 i=0;i<96;++i) glyph[i]=0;
  u8 bg=colors>>12, white=colors&15;
  u16 base=(tile&2047)*32;
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  /* Read each row before writing the frame. The fall uses a different
   * map bank and vertical origin from the street and meeting. */
  for (u8 y=0;y<10;++y) {
    vdp_ctrl_32=to_vdp_addr(addr+y*128);
    for (u8 x=0;x<28;++x) box_under[y][x]=vdp_data_16;
  }
  vdp_ctrl_32=to_vdp_addr(base)|VRAM_W;
  for (u8 i=0;i<5;++i) {
    for (u8 y=0;y<8;++y) {
      u32 pixels=0;
      for (u8 x=0;x<8;++x) {
        u8 d=i==1?y:i==2?x:i==3?(x<y?x:y):0;
        u8 shade=d==0?0:d==1 || d==7?1:d==2 || d==6?2:3;
        u8 color=(colors>>(12-4*shade))&15;
        if (i==4) color=(x>=y/2 && x<8-y/2)?white:bg;
        pixels=pixels<<4|color;
      }
      vdp_data_32=pixels;
    }
  }
  u8 next=5;
  for (const char *s=text;*s;++s) {
    if (*s<=' ' || glyph[*s-' ']) continue;
    glyph[*s-' ']=next;
    /* A VBlank can change the VDP destination between glyphs. */
    vdp_ctrl_32=to_vdp_addr(base+next*32)|VRAM_W;
    for (u8 y=0;y<8;++y) {
      u8 bits=caption_font[*s-' '][y];
      u32 pixels=0;
      for (u8 x=0;x<8;++x) pixels=pixels<<4|((bits&(32>>x))?white:bg);
      vdp_data_32=pixels;
      vdp_data_32=pixels;
    }
    next+=2;
  }
  bios_vblank_wait_default();
  for (u8 y=0;y<10;++y) {
    vdp_ctrl_32=to_vdp_addr(addr+y*128)|VRAM_W;
    for (u8 x=0;x<28;++x) {
      u16 cell=tile+((y==0 || y==9)?1:0)+((x==0 || x==27)?2:0);
      if (x==27) cell|=0x0800;
      if (y==9) cell|=0x1000;
      vdp_data_16=cell;
    }
  }
#ifdef VALIS3_PAL
  ticks=story_sixths(ticks*5+3);
#endif
  u16 line=addr+128+4, pen=line;
  for (u16 t=0;t<ticks;++t) {
    bios_vblank_wait_default();
    if (bios_joy1_hit&PAD_START) { story_skip=1; break; }
#ifdef MEETING_FRAME
    if (addr==BIOS_VDP_DEFAULT_PLANEA+128+4) MEETING_FRAME(t);
#endif
    if (bios_joy1_hit&(PAD_A|PAD_C)) break;
    for (u8 c=0;c<2 && *text;++c) {
      u8 ch=*text++;
      if (ch=='\n') { line+=256; pen=line; continue; }
      if (ch!=' ') {
        u16 top=tile+glyph[ch-' '];
        box_put(pen,top);
        box_put(pen+128,top+1);
      }
      pen+=2;
    }
    if (more && !*text)
      box_put(addr+8*128+50,tile+((t&16)?4:0));
  }
  for (u8 y=0;y<10;++y) {
    vdp_ctrl_32=to_vdp_addr(addr+y*128)|VRAM_W;
    for (u8 x=0;x<28;++x) vdp_data_16=box_under[y][x];
  }
}
