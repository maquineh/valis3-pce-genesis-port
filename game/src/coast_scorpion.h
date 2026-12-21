/* STG2A handler $84CE. Range checks use the signed high byte of
 * Q4 deltas. Keep the fractional position across direction changes. */
static u8 sting_tick,walk_age;
static s16 scorpion_x2;

static void scorpion_reset(s16 x)
{
  sting_tick=0;
  walk_age=1;
  scorpion_x2=x*2;
}

static u8 scorpion_step(StageEnemy *s,s16 px,s16 py,s16 lo,s16 hi)
{
  s16 dx=px*2-scorpion_x2,dy=py-s->y;
  u8 close=dx>=-96 && dx<96;
  s->direction=dx>0;
  if (sting_tick || (close && dy>=-48 && dy<48)) {
    u8 t=sting_tick++;
    if (sting_tick==36) sting_tick=0;
    walk_age=0;
    return t<10?2:t<16?4:t<19?5:t<29?6:t<32?5:4;
  }
  if (!close && dx>=-192 && dx<192) {
    scorpion_x2+=s->direction?1:-1;
    if (scorpion_x2<lo*2) scorpion_x2=lo*2;
    if (scorpion_x2>hi*2) scorpion_x2=hi*2;
    s->x=scorpion_x2>>1;
  }
  u8 t=walk_age++;
  if (walk_age==38) walk_age=0;
  return t<11?0:t<19?1:t<30?2:1;
}
