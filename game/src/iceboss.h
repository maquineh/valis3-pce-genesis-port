#include "story_font.h"

/* The H32 window and uppercase font fit between the two 64x32 maps.
 * Never alias the boss tiles at $7A00..$B77F or BIOS SAT at $B800. */
enum { ICE_WINDOW=0xd000, ICE_FONT=0xd800/32 };
static u8 ice_page,ice_delay;
static void ice_font(void)
{
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(ICE_WINDOW>>10);
  vdp_ctrl_32=to_vdp_addr(ICE_FONT*32)|VRAM_W;
  for (u8 i=0;i<='Z'-' ';++i) {
    for (u8 y=0;y<8;++y) {
      u32 pixels=0;
      for (u8 j=0;j<8;++j) pixels=(pixels<<4)|((caption_font[i][y]&(64>>j))?15:14);
      vdp_data_32=pixels;
    }
  }
}

static void ice_dialog(void)
{
  static const char *const lines[][3]={
    {"ASHURA","YOU ARE STRONG... BUT GLAMES","WILL SOON RULE THREE WORLDS!"},
    {"ASHURA","HE USED HIS THREE GENERALS","AS BAIT TO LURE YOU HERE."},
    {"ASHURA","HE AND HIS ROYAL GUARD ARE","IN THE HUMAN WORLD BY NOW."},
    {"ASHURA","THE TOWER OF GLAMES...","AAAAAH!"},
    {"VALNA","SISTER! THE HUMAN WORLD...",""},
    {"YUKO","HE TRICKED US!","WE HAVE TO GET BACK NOW!"}
  };
  ++ice_page;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(ICE_WINDOW)|VRAM_W;
  for (u8 y=0;y<7;++y) {
    const char *line=y&1?lines[ice_page-1][y/2]:"";
    for (u8 x=0;x<32;++x) {
      u8 c=x>=2 && *line?*line++:' ';
      vdp_data_16=0xe000|(ICE_FONT+c-' ');
    }
  }
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
#ifdef VALIS3_PAL
  ice_delay=150;
#else
  ice_delay=180;
#endif
}

/* The six sequences are packed from the reverse-order STG4C lists.
 * Attack scheduling, velocities and HP are port tuning values. */
enum { ICE_HP=36, ICE_LIST=114, ICE_FRAMES=22 };
static const u8 *ice_art;
static u16 ice_tick;
static u8 ice_pose,ice_clear,ice_load;
static s16 ice_vy[2];

static void ice_begin(void)
{
  s16 shift=((s16)zone_base-(s16)(width-256))*16;
  zone_base=width-256;
  ice_load=0;
  for (u8 i=0;i<STG4A_SWORDS;++i) {
    swords[i].x+=shift;
    swords[i].overlap=0;
  }
  stage_enemies[0].alive=0;
  stage_enemies[1]=(StageEnemy){196,160,0,240,ICE_HP,1,0,0};
  ice_active=1;
  ice_tick=ice_pose=ice_clear=ice_page=ice_delay=0;
}

static void ice_step(s16 px)
{
  StageEnemy *boss=&stage_enemies[1];
  const u8 *seq=ice_art+ICE_LIST*ICE_FRAMES;
  if (ice_load<16) {
    u16 tile=ice_load*31;
    bios_dma_xfer_word_ram(to_vdp_addr((976+tile)*32),seq+210+tile*32,(ice_load==15?27:31)*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    ++ice_load;
    boss->hit_flash=2;
    return;
  }
  if (!boss->alive) {
    if (ice_clear<60) ++ice_clear;
    for (u8 i=0;i<2;i++) column_shots[i].active=0;
    return;
  }
  u16 t=ice_tick;
  if (t<46) ice_pose=seq[t];
  else if (t<72) ice_pose=4;
  else if (t<122) ice_pose=seq[94+t-72];
  else if (t<145) {
    ice_pose=seq[46+t-122];
    boss->y=160-(t-121)*2;
  } else if (t<195) {
    ice_pose=seq[144+t-145];
    if (t<170) --boss->x;
    else ++boss->x;
  } else if (t<220) {
    ice_pose=seq[69+t-195];
    boss->y=160-(219-t)*2;
  } else ice_pose=4;
  if (t==96 || t==169) {
    for (u8 i=0;i<2;++i) {
      ColumnShot *shot=&column_shots[i];
      shot->active=1;
      shot->x=(boss->x-12)*16;
      shot->y=(boss->y-28)*16;
      shot->vx=px<boss->x?-40:40;
      s16 dx=px-boss->x;
      if (dx<0) dx=-dx;
      s32 aim=((s16)stage_player.y-8-(boss->y-28))*40;
      s16 distance=dx+8;
      asm ("divs.w %1,%0" : "+d"(aim) : "d"(distance) : "cc");
      ice_vy[i]=(s16)aim+(i?6:-6);
    }
  }
  for (u8 i=0;i<2;++i) {
    ColumnShot *shot=&column_shots[i];
    if (!shot->active) continue;
    shot->x+=shot->vx;
    shot->y+=ice_vy[i];
    if (shot->x<0 || shot->x>4096 || shot->y<0 || shot->y>2816) shot->active=0;
  }
  if (++ice_tick>=254) ice_tick=46;
}

static u8 ice_frame(u8 last,u8 pose,s16 x,s16 y)
{
  const u8 *list=ice_art+pose*ICE_LIST;
  /* The two encounters have different banks. The low desert shot
   * shares the ring's top, but keeps its own hot base on line 2. */
  u8 ice_blade=ice_active==1 && pose>=13 && pose<=16;
  u8 count=list[1];
  list+=2;
  for (u8 i=0;i<count;++i,list+=4) {
    s16 sx=x+(s8)list[0],sy=y+(s8)list[1];
    if (sx<=-16 || sx>=256 || sy<=-16 || sy>=224) continue;
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=128+sy;
    sat[1]=0x0500;
    u16 tile=(list[2]<<8)|list[3];
    u8 green=ice_active==2 && ((tile>=1400 && tile<1464) || (tile>=448 && tile<456));
    sat[2]=(ice_blade || green?0x8000:0xc000)|tile;
    sat[3]=128+sx;
  }
  return last;
}

static u8 ice_draw(u8 last)
{
  StageEnemy *boss=&stage_enemies[1];
  const u8 *seq=ice_art+ICE_LIST*ICE_FRAMES;
  if (ice_load<16) return last;
  if (boss->alive)
    last=ice_frame(last,ice_pose,boss->x+8,boss->y+16);
  for (u8 i=0;i<2;++i)
    if (column_shots[i].active)
      last=ice_frame(last,seq[194+(ice_tick&15)],column_shots[i].x/16,column_shots[i].y/16);
  for (u8 i=0;i<boss->hp;i+=4) {
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=136;
    sat[1]=0;
    sat[2]=0xe000|BOSS_HEART;
    sat[3]=136+2*i;
  }
  if (!boss->alive && ice_page<=4) {
    last=ice_frame(last,21,boss->x+8,176);
    if (!ice_page) for (u8 i=0;i<4;++i)
      last=ice_frame(last,17+i,boss->x+8+(i&1?1:-1)*ice_clear,
          152+(i<2?-1:1)*ice_clear);
  }
  return last;
}
