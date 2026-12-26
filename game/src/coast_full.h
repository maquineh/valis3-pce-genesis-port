#include "stage2_vertical.h"
/* STG2A coast. The first 320 tiles share VRAM with the soldier close-up.
 * The next three 384-word rows hold independent collision heights. */
extern const u16 coast_full[],coast_plants[];
static u16 camera_y,last_col,last_row;
static u8 wide,hold;
#define COAST_MAP (coast_full+5120+3*384)

static void coast_column(u16 col,u16 top)
{
  if (col>=384) return;
  const u16 *p=COAST_MAP+(col<<6);
  vdp_ctrl_16=VDP_REG_AUTOINC|128;
  for (u16 y=top;y<=top+28 && y<64;++y) {
    if (y==top || !(y&31))
      vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+((y&31)<<7)+((col&63)<<1))|VRAM_W;
    vdp_data_16=p[y];
  }
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
}

static void coast_row(u16 col,u16 y)
{
  if (y>=64) return;
  const u16 *p=COAST_MAP+(col<<6)+y;
  for (u16 i=col;i<=col+32 && i<384;++i,p+=64) {
    if (i==col || !(i&63))
      vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+((y&31)<<7)+((i&63)<<1))|VRAM_W;
    vdp_data_16=*p;
  }
}

static void coast_stream(void)
{
  u16 col=camera_x>>3,top=camera_y>>3;
  if (col+1<last_col || col>last_col+1 || top+1<last_row || top>last_row+1) {
    for (u16 i=0;i<=32;++i) coast_column(col+i,top);
  } else {
    if (col<last_col) coast_column(col,top);
    if (col>last_col) coast_column(col+32,top);
    if (top<last_row) coast_row(col,top);
    if (top>last_row) coast_row(col,top+28);
  }
  last_col=col;
  last_row=top;
}

static void coast_start(void)
{
  motion_reset();
  wide=1;
  hold=0;
  last_row=last_col=999;
  bios_dma_xfer_word_ram(to_vdp_addr(640*32),(u8 *)coast_full,176*16);
  bios_dma_xfer_word_ram(to_vdp_addr(816*32),(u8 *)coast_plants,104*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
}

static u16 coast_support(u16 x,u16 low,u16 high)
{
  const u16 *p=coast_full+5120+(x>>3);
  u16 top=0;
  for (u8 i=0;i<3;++i,p+=384) {
    u16 v=*p;
    /* Sample inside the 1:2 inclines, with the flat ledges unchanged. */
    if ((v&7)==2 || (v&7)==6) {
      s16 offset=(s16)((x&7)>>1)-2;
      u16 col=x>>3;
      if (col && p[-1]==v-4) v+=offset;
      else if (col && p[-1]==v+4) v-=offset;
      else if (col<383 && p[1]==v+4) v+=offset;
      else if (col<383 && p[1]==v-4) v-=offset;
    }
    if (v && v>=low && v<=high && (!top || v<top)) top=v;
  }
  return top;
}

/* STG2A player drops from above and below each overhang. Test in
 * vertical order so a missed upper ledge never masks a lower one.
 * Projectiles retain the original 8px collision map. */
static u16 coast_landing(u16 x,u16 low,u16 high)
{
  if ((x>=565 && x<568) || (x>=600 && x<604)) return 0;
  if (x>=1244 && x<1496) {
    if (x>=1308 && x<=1492 && low<=160 && high>=160) return 160;
    if (x>=1280 && x<1376 && low<=224 && high>=224) return 224;
    return x<1312 && low<=288 && high>=288 ? 288 : 0;
  }
  if (x>=1752 && x<1996) {
    /* Keep the upper incline. The lower shelf stays at 352 across the seam. */
    u16 upper=high<256?high:255;
    u16 h=low<=upper?coast_support(x,low,upper):0;
    if (h) return h;
    if (x>=1884 && x<=1988 && low<=256 && high>=256) return 256;
    if (x>=1792 && x<=1924 && low<=288 && high>=288) return 288;
    return x>=1756 && x<=1972 && low<=352 && high>=352 ? 352 : 0;
  }
  if (x>=2104 && x<2456) {
    if (x>=2140 && x<=2260 && low<=144 && high>=144) return 144;
    if (x>=2304 && x<=2452 && low<=160 && high>=160) return 160;
    if (x>=2108) {
      u16 h=x<2192?192:x<2288?192+((x-2192)>>1):
            x<2304?240:x<2448?248+((x-2304)>>1):320;
      if (h>=low && h<=high) return h;
    }
    if (((x>=2124 && x<=2276) || (x>=2332 && x<=2404)) &&
        low<=432 && high>=432) return 432;
    return 0;
  }
  if (x>=2460 && x<2464 && low<=432 && high>=432) return 432;
  /* The last cliff can be walked under until centre X=2820. */
  if (x>=2776 && x<2920) {
    if (x>=2780 && x<=2916 && low<=160 && high>=160) return 160;
    return (x<=2820 || x>=2917) && low<=192 && high>=192 ? 192 : 0;
  }
  return coast_support(x,low,high);
}

static void coast_move(s16 recoil)
{
  StagePhysics *p=&stage_player;
  s16 x=p->x,feet=p->y+16;
  u16 forced=recoil || p->slide_timer;
  if (forced) motion_reset();
  u16 blocked=0;
  s16 start=x=motion_contact(x,feet,&blocked);
  u8 pad=recoil?0:bios_joy1_hold;
  if (recoil) x+=recoil;
  else if (p->slide_timer) {
    x+=p->slide_dir?3:-3;
    --p->slide_timer;
  } else {
    if (p->grounded && (bios_joy1_hit&PAD_B)) {
      hold=jump_duration(!!(pad&PAD_UP),!!(pad&(PAD_LEFT|PAD_RIGHT)));
    }
    x+=motion_step(!!(pad&PAD_RIGHT)-!!(pad&PAD_LEFT),blocked);
  }
  if (x<0) x=0;
  if (x>3056) x=3056;
  if (forced) x=motion_wall(start,x,feet);
  s16 dy=stage2_vertical(p,&hold,!!(pad&PAD_B),recoil);
  u16 h=0;
  if (p->grounded && dy==0) h=coast_landing(x+8,feet-10,feet+10);
  else if (!recoil) {
    if (p->vy>0) h=coast_landing(x+8,feet-source_descent(p->vy),feet);
  } else if (dy>=0)
    h=coast_landing(x+8,feet-(p->grounded?10:0),feet+(p->grounded?10:dy));
  if (h) { feet=h; p->vy=0; p->grounded=1; }
  else { feet+=dy; p->grounded=0; }
  if (feet<92) { feet=92; p->vy=hold=0; }
  if (feet>504) {
    stage_combat.hp=0;
    stage_combat_set_dead(&stage_combat,1);
  }
  p->x=x;
  p->y=feet-16;
}
