/* STG2A handler $84CE. Range checks use the signed high byte of
 * Q4 deltas. Keep the fractional position across direction changes. */
static u8 sting_tick,walk_age;
static s16 scorpion_x4,scorpion_home,scorpion_speed;

static void scorpion_reset(s16 x)
{
  sting_tick=0;
  walk_age=1;
  scorpion_home=scorpion_x4=x*4;
  scorpion_speed=x==1856?1:-1;
}

static u8 scorpion_step(StageEnemy *s,s16 px,s16 py,s16 lo2,s16 hi2)
{
  s16 dx=px*4-scorpion_x4,dy=py-s->y;
  u8 close=dx>=-192 && dx<192;
  s->direction=dx>0;
  if (sting_tick || (close && dy>=-48 && dy<48)) {
    u8 t=sting_tick++;
    if (sting_tick==36) sting_tick=0;
    walk_age=0;
    return t<10?2:t<16?4:t<19?5:t<29?6:t<32?5:4;
  }
  /* $54E4 reverses at two cells from the spawn cell. During pursuit
   * $5AE0 instead stops at the last supported half-pixel. */
  if (close) scorpion_speed=0;
  else {
    u8 chase=dx>=-384 && dx<384;
    if (chase) scorpion_speed=dx>0?2:-2;
    s16 next=scorpion_x4+scorpion_speed;
    if (next<lo2*2) next=lo2*2;
    if (next>hi2*2) next=hi2*2;
    scorpion_x4=next;
    s->x=next>>2;
    if (!chase && ((next<scorpion_home-96 && scorpion_speed<0) ||
                   (next>=scorpion_home+96 && scorpion_speed>0)))
      scorpion_speed=-scorpion_speed;
    if (scorpion_speed) s->direction=scorpion_speed>0;
  }
  u8 t=walk_age++;
  if (walk_age==38) walk_age=0;
  return t<11?0:t<19?1:t<30?2:1;
}
