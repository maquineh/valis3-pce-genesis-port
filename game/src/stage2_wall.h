#include "stage2_wall_data.h"

/* $4CD9 tests the current feet before applying vertical speed. A step
 * (at most 3 px) may cross one 16px boundary. Keep the last legal
 * pixel even when the proposed movement would overshoot it. */
static s16 stage2_wall(s16 old,s16 next,s16 feet)
{
  if (old==next) return old;
  u16 left=next<old;
  s16 edge=left?(old&~15):((old+15)&~15);
  if (left?next>=edge:next<=edge) return next;
  u16 slot=(edge>>3)+left;
  for (u16 i=wall_offset[slot];i<wall_offset[slot+1];i+=2)
    if (feet>=wall_y[i] && feet<=wall_y[i+1]) return edge;
  return next;
}
