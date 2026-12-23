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

static void coast_move(void)
{
  StagePhysics *p=&stage_player;
  s16 x=p->x,feet=p->y+16;
  u8 pad=bios_joy1_hold;
  if (p->slide_timer) {
    x+=p->slide_dir?3:-3;
    --p->slide_timer;
  } else {
    if (p->grounded && (bios_joy1_hit&PAD_B)) hold=29;
    u8 speed=hold || !p->grounded?3:2;
    if (pad&PAD_LEFT) x-=speed;
    if (pad&PAD_RIGHT) x+=speed;
  }
  if (x<0) x=0;
  if (x>3056) x=3056;
  /* Stop at a riser until the feet clear its lip. A lower ledge at the
   * same X leaves the alternate route through the cliff open. */
  if (((x+8)>>3)!=((p->x+8)>>3) && feet>80) {
    u16 lip=coast_support(x+8,1,feet-11);
    if (lip && !coast_support(x+8,feet-10,504) &&
        !coast_support(p->x+8,lip>10?lip-10:1,lip+10)) x=p->x;
  }
  if (hold && (pad&PAD_B)) { --hold; p->vy=-20; }
  else hold=0;
  if (p->vy<24) p->vy+=2;
  s16 dy=p->vy/4;
  u16 h=dy>=0?coast_support(x+8,feet-(p->grounded?10:0),feet+(p->grounded?10:dy)):0;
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
