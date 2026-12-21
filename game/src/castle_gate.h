/* Sector 464, templates 8 and 9. The bell dispatcher at $9102 uses
 * three separate damage counters. $729D schedules the reinforcements. */
#include "story_font.h"
enum { BELL_TILE=976, DOOR_TILE=BELL_TILE+128, GATE_FONT=1170 };
static const u8 *swing;
static u8 bell_phase,bell_damage,bell_delay,bell_pose,reinforce;

static void gate_load(void)
{
  const u8 *tiles=heights+32+384+16;
  swing=tiles+192*32;
  bios_dma_xfer_word_ram(to_vdp_addr(BELL_TILE*32),tiles,192*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(BIOS_VDP_DEFAULT_WINDOW>>10);
  vdp_ctrl_32=to_vdp_addr(GATE_FONT*32)|VRAM_W;
  for (u8 i=0;i<='Z'-' ';++i)
    for (u8 y=0;y<8;++y) {
      u32 pixels=0;
      for (u8 j=0;j<8;++j) pixels=(pixels<<4)|((caption_font[i][y]&(64>>j))?15:14);
      vdp_data_32=pixels;
    }
}

static void gate_message(void)
{
  static const char *const lines[]={
    "THE BELL OF JUSTICE RINGS!",
    "THE BELL OF TRUTH RINGS!",
    "THE BELL OF COURAGE RINGS!"
  };
  const char *p=lines[bell_phase-1];
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
  for (u8 y=0;y<3;++y)
    for (u8 x=0;x<32;++x) {
      u8 c=y==1 && x>=3 && *p?*p++:' ';
      vdp_data_16=0xc000|(GATE_FONT+c-' ');
    }
  vdp_ctrl_16=VDP_REG_WIN_VPOS|3;
}

static void gate_step(void)
{
  if (bell_delay) {
    u8 elapsed=90-bell_delay;
    bell_pose=elapsed<67?swing[elapsed]:0;
    if (!--bell_delay) vdp_ctrl_16=VDP_REG_WIN_VPOS;
    return;
  }
  if (bell_phase==3) return;
  if (++reinforce>=180) {
    for (u8 i=0;i<2;++i) if (!enemies[i].alive) {
      u16 x=40+(((stage_player.x>>1)+i*48)&127);
      enemies[i]=(StageEnemy){x,176,0,240,3,1,0,0};
      kind[i]=KNIGHT;
      age[i]=strike[i]=pose[i]=0;
      reinforce=0;
      break;
    }
    if (reinforce) reinforce=179;
  }
  if (stage_combat.attack_flash!=7) return;
  s16 dx=200-((s16)stage_player.x+8);
  if (!stage_combat.facing) dx=-dx;
  u8 cast=magic_fx==16;
  if (!(cast && magic_kind==ITEM_THUNDER) &&
      (dx<-8 || dx>(cast?76:46) || stage_player.y>80)) return;
  bell_damage+=3+campaign_items.power+(cast?1:0);
  if (bell_damage>=(bell_phase?20:15)) {
    bell_damage=0;
    ++bell_phase;
    bell_delay=90;
    engine_audio_command(CMD_PLAY_SFX,CITY_SFX_MAGIC);
    gate_message();
    if (bell_phase==3) enemies[0].alive=enemies[1].alive=0;
  }
}

static u8 gate_draw(void)
{
  static const u8 left[]={192,184,184,184,192,200,200,200};
  u8 last=15;
  bios_sprlist[last].next=16;
  piece(16,BELL_TILE+16*bell_pose,left[bell_pose],32,4,4,0);
  last=16;
  if (bell_phase<3 || bell_delay) {
    bios_sprlist[last].next=17;
    draw_actor(17,DOOR_TILE,176,112,64,64,2,0,1,20);
    last=20;
  }
  bios_sprlist[last].next=0;
  return last;
}
