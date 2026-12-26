#ifndef STAGE2_BOXES_H
#define STAGE2_BOXES_H

/* STG2A $56D2. Contact ($C2A7) and weapon targets ($C446) have
 * separate centers and radii. Stored Y is feet-16 except for storm
 * heads where it is feet-120. X always stores center-8. */
typedef struct {
  signed char body_y;
  unsigned char body_rx, body_ry;
  signed char target_y;
  unsigned char target_rx, target_ry, damage;
} AscentBox;

static const AscentBox ascent_boxes[]={
  {0,16,14, -4,16,18,4}, /* 3 scorpion */
  {8,14,16,  8,12,16,3}, /* 4 storm */
  {0,14,14,  0,14,14,2}, /* 5 plant */
  {0,12,12,  0,12,12,2}  /* 6/7 jumpers */
};

static inline const AscentBox *ascent_box(unsigned char i)
{
#ifdef COAST_WORLD
  return ascent_boxes+(i==0 ? 0 : i<7 ? 1 : 2);
#else
  return ascent_boxes+(i==1 ? 0 : i<12 ? 2 : i<14 ? 1 : 3);
#endif
}

static inline unsigned char ascent_overlap(short dx,short dy,short rx,short ry)
{
  return dx>=-rx && dx<=rx && dy>=-ry && dy<=ry;
}

/* $C2A7 retains these boxes during sting and lightning poses. */
static inline unsigned char ascent_contact(unsigned char i,const StageEnemy *e,short px,short py)
{
  const AscentBox *b=ascent_box(i);
  return ascent_overlap(px-e->x,py-8-e->y-b->body_y,3+b->body_rx,22+b->body_ry)
      ? b->damage : 0;
}

static inline unsigned char ascent_target(unsigned char i,const StageEnemy *e,
                                         short x,short y,short rx,short ry)
{
  const AscentBox *b=ascent_box(i);
  return ascent_overlap(x-e->x-8,y-e->y-b->target_y,rx+b->target_rx,ry+b->target_ry);
}

#define ASCENT_HURT 90
#ifdef VALIS3_PAL
#define ASCENT_FLASH 8
#else
#define ASCENT_FLASH 10
#endif
#endif
