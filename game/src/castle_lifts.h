/* STG3A moving stone platforms. The source compares the absolute signed
 * HIGH byte of a 12.4 displacement, so the two turnarounds differ. */
enum { LIFT_TILE=924 };
typedef struct {
  s16 x,y,offset,vx,vy,limit;
} CastleLift;
static CastleLift lifts[4];
static u16 lift_count,lift_clock;
static u8 riding;

static void lifts_reset(void)
{
  const u16 *src=(const u16 *)(heights+width/8+384);
  lift_count=room==1?4:2;
  for (u8 i=0;i<lift_count;++i,src+=4)
    lifts[i]=(CastleLift){src[0],src[1],0,(s8)(src[2]>>8),(s8)src[2],src[3]};
  riding=lift_clock=0;
}

static void lifts_step(void)
{
  ++lift_clock;
  for (u8 i=0;i<lift_count;++i) {
    CastleLift *l=&lifts[i];
    s16 before=l->offset>>4;
    l->offset+=l->vx+l->vy;
    s16 delta=(l->offset>>4)-before;
    s16 dx=l->vx?delta:0,dy=l->vy?delta:0;
    l->x+=dx;
    l->y+=dy;
    if (riding==i+1 && stage_player.grounded) {
      s16 x=stage_player.x+dx;
      stage_player.x=x<0?0:x>width-16?width-16:x;
      stage_player.y+=dy;
    }
    s16 high=l->offset>>8;
    if (high>=l->limit || high<=-l->limit) {
      l->vx=-l->vx;
      l->vy=-l->vy;
    }
  }
}

static s16 lift_floor(s16 center,s16 feet,s16 dest,s16 floor)
{
  riding=0;
  for (u8 i=lift_count;i;--i) {
    const CastleLift *l=&lifts[i-1];
    s16 dx=center-l->x;
    if (dx<=-30 || dx>=30 || feet>l->y+7 || dest<l->y) continue;
    if (floor && feet<=floor+8 && floor<l->y) continue;
    riding=i;
    return l->y;
  }
  return floor;
}
