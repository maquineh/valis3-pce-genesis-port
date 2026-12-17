#ifndef STAGE1A_BEETLE_H
#define STAGE1A_BEETLE_H

extern const u8 res_roof_floor[];

typedef struct {
  s8 vx,vy;                /* pixels and half-pixels per update */
  u8 half,phase,delay,air;
} BeetleMotion;

/* PCE $55F4 checks spawn columns -3,-2 and 17,18 relative to the
 * camera tile. All four beetle anchors are at tile centre (+8). */
static u8 beetle_return(s16 spawn,s16 camera)
{
  s16 offset=spawn-camera;
  return (offset>=-55 && offset<=-24) || (offset>=265 && offset<=296);
}

/* $5BF7 releases the spawn even if the beetle is still falling.
 * Check after motion, independently of the spawn column. */
static u8 beetle_outside(s16 x,s16 y,s16 camera)
{
  s16 offset=x-camera;
  return offset < -64 || offset >= 320 || y < -64 || y >= 320;
}

/* PCE $8150. Move with the previous velocity before choosing the
 * next one. $9E9B measures distance from the previous X in 16px blocks. */
static void beetle_step(s16 player,s16 *x,s16 *y,BeetleMotion *m)
{
  s16 old=*x, gap=player-old;
  *x+=m->vx;
  s16 floor=old>=0 && old<2048?res_roof_floor[old>>3]:0;
  /* Upper surfaces of the two signs and the lower ledge at the gap. */
  if (((old>=1536 && old<1584) || (old>=1664 && old<1712)) &&
      *y>=144 && *y<152) floor=144;
  if (old>=992 && old<1056 && *y>=208) floor=208;
  if (m->vy>=0 && floor && *y>=floor && *y-floor<8) {
    *y=floor;
    m->half=m->air=0;
    /* Keep the byte at offset 1 separate from half on the 68000. */
    *(volatile s8 *)&m->vy=0;
  } else {
    if (m->vy<5) ++m->vy;
    if (!m->vy) m->vy=1;
    s16 delta=m->half+m->vy;
    *y+=delta>>1;
    m->half=delta&1;
    if (m->air && m->air<255) ++m->air;
  }
  if (m->delay) { --m->delay; return; }
  if (m->vy) return;
  m->vx=gap<0?-1:1;
  /* $2776 cycles through one leap and three walking passes. The
   * 50/100 timers each expire one update before the next decision. */
  if (!m->phase) {
    if (gap < -80 || gap>=80) return;
    m->vx*=2;
    m->vy=-16;
    m->air=1;
    m->delay=50;
  } else {
    if (gap < -48 || gap>=48) return;
    m->delay=100;
  }
  m->phase=(m->phase+1)&3;
}

static u8 beetle_pose(u8 air,u16 age)
{
  /* Fold the wings through the neutral pose at the top of the arc.
   * Hold the dive on long falls instead of cycling the walking frames. */
  if (air) return air<=2?0:air<=5?1:air<=11?3:air<=15?1:4;
  u8 t=age%38;
  return t<8?0:t>=19 && t<27?2:1;
}
#endif
