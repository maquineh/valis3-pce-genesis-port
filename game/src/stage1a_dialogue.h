/* STG1A. Portuguese adaptation of the text pages in the rooftop sequence.
 * Room 2 borrows its HUD tiles only while the simulation is stopped. */
#include "stage1a_letters.h"
static u8 story_skip;
static void story_page(u8 room,const char *text)
{
  if (story_skip) return;
  const u16 base=room==1?1312:1364;
  const u16 addr=room==1?STAGE1A_WINDOW_ADDR+6*128:STAGE1A_ROOM2_WINDOW_ADDR;
  if (room==2) {
    for (u8 i=0;i<80;i++)
      if (bios_sprlist[i].pos_y<176) bios_sprlist[i].pos_y=0;
    bios_copy_sprlist();
  }
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(base*32)|VRAM_W;
  for (u16 i=0;i<sizeof(story_font);i++) {
    u8 row=story_font[i];
    u32 bits=0;
    for (u8 j=0;j<8;j++) {
      bits=(bits<<4)|((row&128)?(room==1?13:12):1);
      row<<=1;
    }
    vdp_data_32=bits;
  }
  bios_vblank_wait_default();
  for (u8 y=0;y<6;y++) {
    vdp_ctrl_32=to_vdp_addr(addr+y*128)|VRAM_W;
    for (u8 x=0;x<40;x++) {
      u8 tile=0;
      if (!x || x==39 || !y || y==5) tile=1;
      else if (x>=2 && x<38 && *text && *text!='\n') {
        u8 c=*text++;
        tile=c==' '?0:c>='A'?c-'A'+2:c=='!'?28:c=='?'?29:c==':'?30:c==','?31:32;
      }
      vdp_data_16=0x8000|(base+tile);
    }
    if (y && y<5 && *text=='\n') ++text;
  }
  if (room==1) vdp_ctrl_16=VDP_REG_WIN_VPOS|12;
  for (u16 i=0;i<210;i++) {
    bios_vblank_wait_default();
    if (bios_joy1_hit&PAD_START) { story_skip=1; break; }
    if (bios_joy1_hit&(PAD_A|PAD_C)) break;
  }
  if (room==1) vdp_ctrl_16=VDP_REG_WIN_VPOS|6;
  else {
    stage1a_upload_word_ram_tiles(base,res_stage1a_room2_native_hud_tiles,33);
    stage1a_write_room2_native_hud(stage1a_room2_script_map_index>=STAGE1A_ROOM2_NATIVE_PALETTE_SWITCH_MAP);
  }
}

static void story_dialogue(u8 room)
{
  if (room==1) {
    switch (stage1a_room1_event_tick) {
      case 35:
        if (bios_joy1_hold&PAD_UP) story_skip=1;
        story_page(1,"CHAM:\nYUKO! RAMSES QUER INVADIR A TERRA\nE O MUNDO DOS SONHOS.\nPRECISAMOS DE VOCE!");
        break;
      case 85:
        story_page(1,"CHAM:\nCOMO ME ENCONTROU TAO DEPRESSA?");
        break;
      case 122:
        story_page(1,"YUKO:\nSOLTE A CHAM!");
        break;
      case 253:
        story_page(1,"CHAM:\nYUKO, PEGUE!");
        break;
      case 281:
        story_page(1,"YUKO:\nMINHA ESPADA DE VALIS!");
        break;
    }
  } else if (room==2 && stage1a_room2_script_tick==350)
    story_page(2,"YUKO:\nPRECISO ALCANCAR A ESPADA!");
}
