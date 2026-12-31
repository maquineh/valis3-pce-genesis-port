/* Genesis (USA), room 25. Local X=0..255, Y is the cartridge anchor
 * before the 32-pixel HUD offset. Both city saves and STG1A use this clock.
 * Each caller keeps its own player physics, HP, magic and contact rules. */
enum { DEMON_IDLE, DEMON_RISE, DEMON_FAN, DEMON_WINDUP, DEMON_CHAIN };
enum { DEMON_SHOTS=5, DEMON_LINKS=12 };

typedef struct {
  s32 x,y;                    /* centre, Q10 */
  s16 dx,dy;
  u8 age;
} DemonShot;

static struct {
  s16 x, y8;
  s8 face, drift, spread;
  u8 state, tick, seed, hover, length, fired;
  DemonShot shot[DEMON_SHOTS];
} demon;

static void demon_reset(void)
{
  /* First decision 106 updates after the dialogue ($A59C). */
  demon.x=192;
  demon.y8=145*8+2;
  demon.state=DEMON_IDLE;
  demon.tick=150;
  demon.hover=64;
  demon.seed=0;
  demon.face=-1;
  demon.length=0;
  for (u8 i=0;i<DEMON_SHOTS;++i) demon.shot[i].age=0;
}

/* Angles are in 1/256 turns clockwise from down. Shots use multiples
 * of four. A quarter wave also supplies the hover and the link ripple. */
static s16 demon_sine(u8 angle)
{
  static const s16 wave[]={0,201,400,595,784,965,1138,1299,1448,
                           1583,1703,1806,1892,1960,2009,2038,2048};
  u8 i=((angle+2)>>2)&31;
  s16 v=wave[i>16 ? 32-i : i];
  return angle&128 ? -v : v;
}

static s16 demon_bottom(void)
{
  return (demon.y8>>3)+32+(demon_sine(demon.hover+64)>>9);
}

/* $3E84 divides each quadrant into four sectors. Re-evaluate the aim
 * on every shot, accumulating the signed 12-unit sweep from $A6B0. */
static void demon_launch(u8 slot,s16 player,s16 feet)
{
  DemonShot *p=&demon.shot[slot];
  s16 x=demon.x+24*demon.face, y=(demon.y8>>3)-8;
  s16 dx=player-x, dy=feet+56-y;
  s16 a=dx<0 ? -dx : dx, b=dy<0 ? -dy : dy;
  s16 angle=b>=a ? (b>=2*(a|1) ? 8 : 24) : (a>=2*(b|1) ? 56 : 40);
  if (dy<0) angle=128-angle;
  if (dx<0) angle=-angle;
  demon.spread+=dx<0 ? -12 : 12;
  angle+=demon.spread;
  p->x=(s32)x*1024;
  p->y=(s32)y*1024;
  p->dx=demon_sine(angle);
  p->dy=demon_sine(angle+64);
  p->age=1;
}

static void demon_move_shots(void)
{
  for (u8 i=0;i<DEMON_SHOTS;++i) {
    DemonShot *p=&demon.shot[i];
    if (!p->age) continue;
    p->x+=p->dx;
    p->y+=p->dy;
    if (++p->age>=192 || p->x < -8L*1024 || p->x>=264L*1024 ||
        p->y<24L*1024 || p->y>=184L*1024) p->age=0;
  }
}

static void demon_step(s16 player,s16 feet)
{
  u8 t=++demon.tick;
  /* Low three bits at $F409 on the idle US route. Between decisions
   * even seeds alternate by 4 each gameplay tick, odd seeds hold. */
  if (!(demon.seed&1)) demon.seed^=4;
  if (demon.state==DEMON_WINDUP) {
    /* Back away for 32 ticks, tracking a player who crosses behind. */
    demon.face=player>demon.x ? 1 : -1;
    demon.x-=demon.face;
    if (t==32) demon.state=DEMON_CHAIN;
    return;
  }
  if (demon.state==DEMON_CHAIN) {
    if (t<=59) demon.length+=6;         /* 27 steps, overshoot to 162 */
    else if (demon.length) demon.length-=2;
    else demon.state=DEMON_IDLE;
    return;
  }
  demon.hover+=2;
  if (demon.state==DEMON_RISE) {
    demon.x+=demon.drift;
    demon.y8-=34-t;                     /* -4.125 px, +0.125 per tick */
    if (t==33) {
      demon.state=DEMON_FAN;
      demon.tick=0;                     /* $A65E restarts the attack clock */
      demon.spread=0;
      demon.fired=0;
    }
    return;
  }
  if (demon.state==DEMON_FAN) {
    if (t==1) demon.x+=demon.drift;
    if (demon.fired<DEMON_SHOTS && t==14+6*demon.fired)
      demon_launch(demon.fired++,player,feet);
    if (t==48) demon.state=DEMON_IDLE;
    return;
  }
  demon.face=player>demon.x ? 1 : -1;
  if (demon.x<64) ++demon.x;
  if (demon.x>=192) --demon.x;
  if (demon.y8<145*8) {
    if (t!=49) demon.y8+=4;
  } else if (!t) {
    /* $0F26/$A5A4. Only bit 2 is tested. Use a private sequence so
     * star rewards and PAL presentation frames cannot change the fight. */
    demon.seed=5*demon.seed-1;
    demon.drift=demon.x<128 ? 1 : -1;
    demon.state=(demon.seed&4) ? DEMON_RISE : DEMON_WINDUP;
  }
}

/* The twelve links are visual. The damaging ball stays on the centreline. */
static s16 demon_tip(void)
{
  return demon.x+demon.face*demon.length;
}

static s16 demon_link_x(u8 i)
{
  u16 offset=i*demon.length;
  return demon.x+demon.face*(s16)(offset/11);
}

static s16 demon_link_y(u8 i)
{
  return (demon.y8>>3)-2+(demon_sine(8*demon.tick+18*i+64)>>8);
}

/* One 4bpp ring in the shared boss palette. The flame bank is unused in
 * the arena. In the legacy city this slot is below the dialogue tiles. */
static void demon_load_link(u16 tile)
{
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(tile*32)|VRAM_W;
  vdp_data_32=0x00eeee00;
  vdp_data_32=0x0effaae0;
  vdp_data_32=0xefa00abe;
  vdp_data_32=0xeae00ebe;
  vdp_data_32=0xeae00ebe;
  vdp_data_32=0xeab00bbe;
  vdp_data_32=0x0eabbbe0;
  vdp_data_32=0x00eeee00;
}
