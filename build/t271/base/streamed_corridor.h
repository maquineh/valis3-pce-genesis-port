#ifndef VALIS_STREAMED_CORRIDOR_H
#define VALIS_STREAMED_CORRIDOR_H
/* Two 64-cell rings and one support sample per 8px column. */
static const vdp_reg stage_vdp_regs[]={
  VDP_REG_PL_SIZE|VDP_PL_W64|VDP_PL_H32,VDP_REG_MODE4,VDP_REG_MODE3,
  VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,0};

static void write_column(const u16 *map,u16 base,u16 x,u16 count)
{
  if (x>=count) return;
  vdp_ctrl_32=to_vdp_addr(base+2*(x&63))|VRAM_W;
  const u16 *p=map+28*x;
  for (u8 i=0;i<28;++i) vdp_data_16=*p++;
}

#ifdef STG4B_GUARDIAN_ROOM
static void guard_restore_actors(void);
/* Retry jumps from x=1280 to x=0 with the display already scanning.
 * In the 64-column rings the arena starts at A32/B16. Fill the visible
 * width first, then switch both scroll words before the sky ends. The
 * extra column for sub-tile scrolling would overwrite the arena's left
 * edge if written during the first pass. */
__attribute__((noinline,cold))
static void guard_load_origin(void)
{
  for (u16 x=0;x<32;++x) write_column(front,BIOS_VDP_DEFAULT_PLANEA,x,width/8);
  for (u16 x=0;x<32;++x) write_column(rear,BIOS_VDP_DEFAULT_PLANEB,x,width/16+16);
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_32=0;
  guard_restore_actors();
  vdp_ctrl_16=VDP_REG_AUTOINC|128;
  write_column(front,BIOS_VDP_DEFAULT_PLANEA,32,width/8);
  write_column(rear,BIOS_VDP_DEFAULT_PLANEB,32,width/16+16);
  last_b=0;
}
#endif

static void update_plane(const u16 *map,u16 base,u16 count,u16 col,u16 *last)
{
  if (col==*last) return;
  if (col==*last+1) write_column(map,base,col+32,count);
  else if (col+1==*last) write_column(map,base,col,count);
#ifdef STG4B_GUARDIAN_ROOM
  /* A full refill at the origin loads B as well. Keep it here so the
   * retry still consumes input before the transfer crosses VBlank. */
  else if (base==BIOS_VDP_DEFAULT_PLANEA && !col) guard_load_origin();
#endif
  else for (u16 x=col;x<=col+32;++x) write_column(map,base,x,count);
  *last=col;
}

static void stage_scroll(void)
{
  camera_x=stage_player.x>120?stage_player.x-120:0;
#ifdef PHASE4_WORLD
  if (ice_active) camera_x=width-256;
#endif
  if (camera_x>width-256) camera_x=width-256;
  vdp_ctrl_16=VDP_REG_AUTOINC|128;
  update_plane(front,BIOS_VDP_DEFAULT_PLANEA,width/8,camera_x/8,&last_a);
  update_plane(rear,BIOS_VDP_DEFAULT_PLANEB,width/16+16,camera_x/16,&last_b);
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=-camera_x;
  vdp_data_16=-(camera_x>>1);
}

static u16 support(u16 x)
{
#ifdef FOREST_WORLD
  /* Samples are centered at +4. Recover the half-speed slope at the
   * four page seams, where the first step is 8px instead of 10px. */
  if (!room && (x&255)<8 && x>=256 && x<width-8) {
    u16 col=x>>3;
    s16 h=heights[col],change=h-heights[col-1];
    if (change==10 && heights[col+1]==h+4) return h-2+((x&7)>>1);
    if (change==-10 && heights[col+1]==h-4) return h+2-((x&7)>>1);
  }
#endif
#ifdef PHASE4_WORLD
  /* Use the 7px foot span on ice ledges. Keep the center sample
   * on slopes and never reach across a full cell of empty space. */
  if (sector==624 && x>=3 && x<width-3 && !heights[x>>3]) {
    u16 left=heights[(x-3)>>3];
    return left?left:heights[(x+3)>>3];
  }
#endif
  return heights[x>>3];
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  s16 x=p->x,feet=p->y+16;
  if (p->slide_timer) {
    x+=p->slide_dir?3:-3;
    --p->slide_timer;
  } else {
    if (bios_joy1_hold&PAD_LEFT) x-=2;
    if (bios_joy1_hold&PAD_RIGHT) x+=2;
    if (p->grounded && (bios_joy1_hit&PAD_B)) {
      jump_hold=18;
#ifdef CASTLE_WORLD
      jump_hold=24;
#endif
    }
  }
  if (x<0) x=0;
  if (x>width-16) x=width-16;
  if (jump_hold && (bios_joy1_hold&PAD_B)) { p->vy=-20; --jump_hold; }
  else jump_hold=0;
  if (p->vy<24) p->vy+=2;
  s16 step=p->vy/4, dest=feet+(step?step:1);
  s16 floor=support(x+8);
  if (p->grounded && floor && feet>floor+8) {
    x=p->x;
    floor=support(x+8);
  }
#ifdef CASTLE_WORLD
  if (step>=0) floor=lift_floor(x+8,feet,dest,floor);
  else riding=0;
#endif
  if (floor && step>=0 && feet<=floor+8 && (dest>=floor || (p->grounded && floor<=feet+8))) {
    dest=floor; p->grounded=1; p->vy=0;
  } else p->grounded=0;
  if (dest<48) { dest=48; p->vy=0; jump_hold=0; }
  if (dest>232) { stage_combat.hp=0; stage_combat_set_dead(&stage_combat,1); }
  p->x=x; p->y=dest-16;
}

#endif
