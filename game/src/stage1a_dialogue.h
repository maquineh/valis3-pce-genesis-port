/* Only CRAM 42 belongs exclusively to the skyline. Keep the same
 * 165-frame cycle during the conversation and during the jump. */
static u8 meeting_flash;
static void meeting_lights(void)
{
  u8 t=meeting_flash;
  vdp_ctrl_32=to_vdp_addr(42*2)|CRAM_W;
  vdp_data_16=t<12 || t==104?0x02c:t<32?0x20a:t<48?0x208:
              t<60?0x206:t<68?0x204:0x402;
  if (++meeting_flash==165) meeting_flash=0;
}
/* Start on the held pose, after the text has appeared. A fast page
 * advance still gets the cue once. Start skips the scene entirely. */
static void meeting_frame(u16 tick)
{
  meeting_lights();
#ifdef VALIS3_PAL
  const u16 cue=20;
#else
  const u16 cue=24;
#endif
  if (stage1a_room1_event_tick==STAGE1A_ROOM1_TYPE17_SWAP_UPDATE &&
      (tick==cue || (tick<cue && (bios_joy1_hit&(PAD_A|PAD_C)))))
    engine_audio_command(CMD_CHAM_VOICE,1);
}
#define MEETING_FRAME(t) meeting_frame(t)
#include "stage1a_text.h"

static void story_fade(u8 hold)
{
  /* Fade after Yuko clears the frame, then leave time for the cut. */
  for (u8 step=0;step<8;++step) {
    bios_vblank_wait_default();
    vdp_ctrl_16=VDP_REG_AUTOINC|2;
    vdp_ctrl_32=CRAM_W;
    for (u8 i=0;i<64;++i) {
      u16 c=bios_palette[i];
      if (c&0xe00) c-=0x200;
      if (c&0x0e0) c-=0x020;
      if (c&0x00e) c-=0x002;
      bios_palette[i]=c;
      vdp_data_16=c;
    }
    bios_vblank_wait_default();
#ifndef VALIS3_PAL
    bios_vblank_wait_default();
#endif
  }
#ifdef VALIS3_PAL
  hold=story_sixths(hold*5);
#endif
  while (hold--) bios_vblank_wait_default();
}

/* NTSC durations measured in the user's longplay (7:22 to 8:14).
 * The PCE waits for page advances. Auto-advance follows the recording.
 * Use the names from the opening subtitles for continuity. */
static void meeting_line(const char *text,u16 ticks,u8 more)
{
  if (!story_skip)
    dialogue_box(BIOS_VDP_DEFAULT_PLANEA+128+4,
                 0xa000|(STAGE1A_ROOM1_HUD_BASE+STAGE1A_ROOM1_HUD_COUNT),
                 0x58ac,text,ticks,more);
}

static void story_dialogue(u8 room)
{
  if (room==2) {
    if (stage1a_room2_script_tick==705) {
      /* Sword meets Yuko at tick 704. Hold that pose before the change. */
      dialogue_box(stage1a_room2_script_active_map_base+52*128+4,
                   0xa000|1262,0xf8ac,"My Sword of\nVali-i-i-s-s!!!",354,0);
    }
    return;
  }
  switch (stage1a_room1_event_tick) {
    case 0:
      if (bios_joy1_hold&PAD_UP) story_skip=1;
      meeting_line("YUKO:\nWho are you? How did you\nget my sword?",194,1);
      meeting_line("CHAM:\nI'm Cham. I need your\nsword to defeat Glames.",226,1);
      meeting_line("Glames is about to\ninvade Earth and the\nDream World.",190,1);
      meeting_line("DEMON:\nEnough talk! I've\nfinally found you, Cham.",217,1);
      meeting_line("CHAM:\nWhat?! How did you find\nme so quickly?",118,0);
      break;
    case STAGE1A_ROOM1_TYPE17_SWAP_UPDATE:
      meeting_line("CHAM:\nAaaaaaah...!",138,0);
      break;
    case 188:
      meeting_line("DEMON:\nI can't let you reveal\nGlames' plans.",132,1);
      meeting_line("YUKO:\n...Huh?",104,0);
      break;
    case STAGE1A_ROOM1_TYPE18_START_UPDATE:
      meeting_line("CHAM:\nYuko, help me!",120,0);
      break;
    case 282:
      meeting_line("YUKO:\nMy Sword of Valis!",55,0);
      break;
  }
  if (story_skip) {
    stage1a_room1_event_tick=287;
    stage1a_events[STAGE1A_TYPE17_EVENT].frame=0xff;
    stage1a_events[STAGE1A_TRANSFORM_EVENT].frame=0xff;
  }
}

/* PCE boss1 movie and sound21b RAM, frames 659..786. Walking begins
 * three ticks after the blade moves again. X advances 1.5 px per tick.
 * The scripted leap has its own gravity, independent of player input. */
static void meeting_pose(u16 t,u16 *x,u16 *y,u8 *walk,u8 *air)
{
  static const u8 jump_y[]={
    205,202,199,196,193,190,187,184,181,178,175,172,169,166,163,160,157,
    154,151,149,147,146,145,145,146,147,149,151,154,157,161,165
  };
  *x=32;
  *y=208;
  *walk=*air=0;
  if (t<285) return;
  u16 run=t-285;
  *x+=run<104?run*3/2:156;
  if (run<55) {
    *walk=1+run%STAGE1A_ROOM1_WALK_TICKS;
    return;
  }
  u16 j=run-55;
  *y=j<sizeof(jump_y)?jump_y[j]:170+5*(j-sizeof(jump_y));
  *air=j<24?STAGE1A_ROOM1_JUMP_FRAME:STAGE1A_ROOM1_FALL_FRAME;
}
