/* STG2A $24A0 in half pixels, converted to StagePhysics quarters.
 * The source checks the floor before moving. Return the previous descent
 * for the support query, including the frame after crossing a ledge. */
static s16 source_vertical(s16 *vy,u8 sustain)
{
  if (sustain) *vy=-10;
  else if (*vy<198) *vy+=2;
  if (!*vy) *vy=2;
  return *vy>20 ? 5 : *vy>>2;
}

/* $4990..$49AB. Up alone adds six updates at takeoff. */
static u8 jump_duration(u8 up,u8 sideways)
{
  return up && !sideways ? 25 : 19;
}

static s16 stage2_vertical(StagePhysics *p,u8 *remaining,u8 held,s16 recoil)
{
  if (recoil) {
    *remaining=0;
    return hurt_vertical(p);
  }
  if (*remaining && held) {
    --*remaining;
    return source_vertical(&p->vy,1);
  }
  *remaining=0;
  return source_vertical(&p->vy,0);
}

static s16 source_descent(s16 vy)
{
  return vy<=2 ? 0 : vy>22 ? 5 : (vy-2)>>2;
}
