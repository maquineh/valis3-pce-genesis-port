/* STG2A $24B9 and $238A. Store the fractional byte in sixteenths. */
#include "stage2_contact_data.h"
static s16 walk_speed,walk_fraction;

static void motion_reset(void)
{
  walk_speed=walk_fraction=0;
}

static s16 motion_step(s16 dir,u16 blocked)
{
  s16 v=walk_speed;
  if (!dir) v+=(v<0)-(v>0);
  else {
    v+=4*dir;
    if (v*dir<=0 || v*dir>20) v=20*dir;
  }
  if (blocked & (v<0?1:2)) v=0;
  walk_speed=v;
  if (blocked&4) return 0; /* $4E47: feet outside the last screen */
  s16 magnitude=v<0?-v:v;
  s16 delta=magnitude==20?24:magnitude?(1<<(magnitude>>2)):0;
  s16 q=walk_fraction+(v<0?-delta:delta);
  walk_fraction=q&15;
  return q>>4;
}

/* Rows include three tiles above the room. $4C12 rounds the foot
 * up to the next row when the head overlaps solid terrain. */
static u16 solid_at(s16 col,u16 row)
{
  if ((u16)col>=16*(sizeof contact_rows[0]/sizeof(u16)) ||
      row>=sizeof contact_rows/sizeof contact_rows[0]) return 0;
  return contact_rows[row][col>>4] & (1u<<(col&15));
}

static u16 side_contact(s16 col,u16 row,u16 half,u16 skip)
{
  return (!skip && solid_at(col,row)) || solid_at(col,row+1) ||
         solid_at(col,row+2) || (half && solid_at(col,row+3));
}

/* $4C41 tests the left side first. A snap changes the right probe.
 * Velocity is cancelled only on the blocked side, before $4D45
 * accumulates the fractional displacement. */
static s16 motion_contact(s16 x,s16 feet,u16 *blocked)
{
  u16 row=(u16)feet>>4,half=feet&8;
  /* $4AB2: project the feet onto a ramp before the side tests.
   * Only the upper/lower half matters here. At an exact row boundary
   * the top of the preceding ramp is still eligible. */
  u16 col=(x+8)>>4,word=col>>4,bit=1u<<(col&15);
  const u16 width=sizeof contact_rows[0]/sizeof(u16);
  const u16 height=sizeof contact_rows/sizeof contact_rows[0]-3;
  *blocked=0;
  if (row>=height || word>=width) return x;
  if (!(feet&15) && !(ramp_rows[row+3][word]&bit) && (ramp_rows[row+2][word]&bit))
    --row;
  if (ramp_rows[row+3][word]&bit) half=ramp_rows[row+3][word+width]&bit;
  u16 skip=solid_at(col,row);
  if (half && skip) { ++row; half=0; }
  if (side_contact((x-1)>>4,row,half,skip)) {
    x=(x+8)&~15;
    *blocked=1;
  }
  if (side_contact((x+16)>>4,row,half,skip)) {
    x=(x+8)&~15;
    *blocked|=2;
  }
  if (row>=height) *blocked|=4;
  return x;
}

static s16 motion_wall(s16 old,s16 next,s16 feet)
{
  s16 result=stage2_wall(old,next,feet);
  if (result!=next) motion_reset();
  return result;
}
