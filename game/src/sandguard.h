/* Record 0 in STG4B. The alternate sprite bank replaces the regular
 * actors only after the last page of the desert has scrolled into view. */
static u16 guard_tick;
static u8 guard_load,guard_pose,guard_clear,guard_shot;
static s16 guard_x;

static void guard_begin(void)
{
  const u8 *header=(const u8 *)(sites+site_count);
  ice_art=header+4;
  guard_x=((header[0]<<8)|header[1])-width+256;
  guard_tick=0;
  guard_load=0;
  guard_clear=0;
  guard_shot=0;
  guard_pose=0;
  ice_active=2;
  s16 shift=((s16)zone_base-(s16)(width-256))*16;
  zone_base=width-256;
  for (u8 i=0;i<STG4A_SWORDS;++i) {
    swords[i].x+=shift;
    swords[i].overlap=0;
  }
  for (u8 i=0;i<10;++i) sand[i].vx=0;
  stage_enemies[1]=(StageEnemy){guard_x-8,160,0,240,header[2],0,0,0};
}

static void guard_step(void)
{
  StageEnemy *boss=&stage_enemies[1];
  ColumnShot *shot=&column_shots[0];
  if (guard_load<16) {
    /* 31 tiles per blank, ending immediately before the SAT. */
    u16 tile=guard_load*31;
    bios_dma_xfer_word_ram(to_vdp_addr((976+tile)*32),ice_art+18*ICE_LIST+tile*32,31*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    if (++guard_load==16) boss->alive=1;
    return;
  }
  if (!boss->alive) {
    shot->active=0;
    if (guard_clear<48) ++guard_clear;
    return;
  }

  /* $23 and $24 each wind up for 48 ticks, change pose for seven,
   * then release pattern 11 or 10 during the final 32-tick hold. */
  if (shot->active) {
    shot->x+=shot->vx;
    if (shot->x < -256) shot->active=0;
  }
  u16 t=guard_tick;
  if (t>=298) {
    guard_pose=9;
    if (t<330) guard_x-=2;
    else guard_x+=2;
    boss->x=guard_x-8;
  } else {
    u8 high=t>=149;
    if (high) t-=149;
    guard_pose=t<2 || t>=89?0:t<50?(high?5:3):t<57?(high?6:0):(high?7:4);
    if (t==65) {
      guard_shot=high?10:14;
      shot->active=1;
      shot->vx=-16;
      shot->x=(guard_x-24)*16;
      shot->y=(high?128:176)*16;
    }
  }
  if (++guard_tick==362) guard_tick=0;
}

static u8 guard_draw(u8 last)
{
  StageEnemy *boss=&stage_enemies[1];
  if (guard_load<16) return last;
  if ((boss->alive && !(boss->hit_flash&1)) ||
      (!boss->alive && guard_clear<32 && !(guard_clear&2)))
    last=ice_frame(last,guard_pose,guard_x,176);
  if (column_shots[0].active)
    last=ice_frame(last,guard_shot+((guard_tick>>1)&3),column_shots[0].x/16,column_shots[0].y/16);
  for (u8 i=0,x=136;i<boss->hp;i+=12,x+=8) {
    bios_sprlist[last].next=last+1;
    ++last;
    bios_sprlist[last].pos_x=x;
    bios_sprlist[last].pos_y=136;
    bios_sprlist[last].width=0;
    bios_sprlist[last].height=0;
    bios_sprlist[last].tile=PLAYER_TILE+48;
  }
  bios_sprlist[last].next=0;
  return last;
}
