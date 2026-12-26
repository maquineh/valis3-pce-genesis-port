/* Sector 384, records 12..33. Slots use the source order even at the
 * overlapping pair at x=960/992. Positions are relative to the playfield. */
typedef struct {
  u16 x;
  u8 y,kind,hp,pad;
} ForestRecord;
typedef struct {
  s16 fx,fy,vx,vy;
  u8 id,kind,frame,tick,delay,turn,jump,pending;
} ForestActor;
static ForestActor woodland[STAGE_ENEMY_MAX];
static u8 visited[22],forest_entry;

/* STG2B $56D2 loads offsets from the feet and radii for $C446.
 * The actor record is stored at center-8, feet-16 in the port. */
static u8 forest_wave_target(const AscentWave *w,u8 i)
{
  const ForestActor *a=&woodland[i];
  const StageEnemy *e=&enemies[i];
  if (a->kind==3) return wave_touches(w,e->x+8,e->y+16,0,0);
  if (a->kind==6) {
    /* $C446 drops the fraction of the separation, not the position. */
    s16 dx=(w->x-e->x-8)*16-a->fx;
    s16 dy=(w->y-e->y+8)*16-a->fy;
    return w->ticks && dx>-11*16 && dx<11*16 && dy>-45*16 && dy<45*16;
  }
  return wave_touches(w,e->x+8,e->y,12,4);
}

/* PCE $C41C scans enemies, then shots in descending slot order.
 * $291F retains one slot per enemy until an eligible scan finds no
 * overlap. It survives gaps during hit stun, even after slot reuse. */
static u8 last_wave[STAGE_ENEMY_MAX];
static void forest_motion(void);
static u8 forest_wave_step(void)
{
  u8 hit=0, steps=1;
#ifdef VALIS3_PAL
  /* Keep both shots on one source clock while they coexist. */
  if (++waves[0].phase==5) { waves[0].phase=0; steps=2; }
#endif
  while (steps--) {
    forest_motion();
    for (u8 j=0;j<2;++j) {
      AscentWave *w=&waves[j];
      if (!w->ticks || !--w->ticks) continue;
      w->x+=w->dx;
      if (w->x-camera_x < -16 || w->x-camera_x >= 272) w->ticks=0;
    }
    for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
      StageEnemy *e=&enemies[i];
      if (!e->alive) continue;
      if (e->hit_flash) continue;
      if (woodland[i].delay) continue;
      u8 touch=0;
      for (u8 j=0;j<2;++j) {
        const AscentWave *w=&waves[j];
        if (!w->ticks || !forest_wave_target(w,i)) continue;
        touch=9-j;
        if (touch==last_wave[i]) continue;
        e->hp=e->hp>w->damage ? e->hp-w->damage : 0;
        if (!e->hp) e->alive=0;
        else e->hit_flash=10;
        hit=1;
        break;
      }
      last_wave[i]=touch;
    }
  }
  /* The shared combat pass decrements flash once after this scan. */
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i)
    if (enemies[i].alive && enemies[i].hit_flash) ++enemies[i].hit_flash;
  return hit;
}

static void forest_reset(void)
{
  forest_entry=1;
  for (u8 i=0;i<22;++i) visited[i]=0;
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    woodland[i].kind=0;
    enemies[i].alive=0;
  }
}

/* $7A34 bins floor(16*abs(dy)/abs(dx)) using $7B05. The source
 * saturates at 128 pixels vertically. Keep the subpixel remainder on
 * subsequent turns and compare products in a bounded 16-bit range. */
static void forest_aim(ForestActor *a,s16 dx,s16 dy)
{
  static const s8 wave[2][16]={
    {0,12,22,29,32,29,22,12,0,-12,-22,-29,-32,-29,-22,-12},
    {0,4,8,11,12,11,8,4,0,-4,-8,-11,-12,-11,-8,-4}
  };
  dx=dx*16-a->fx;
  dy=dy*16-a->fy;
  u16 x=dx<0?-dx:dx,y=dy<0?-dy:dy;
  u8 bin=7;
  if (x && y<2048) {
    y<<=4;
    if (y<16*x)
      bin=y<6*x?(y<3*x?0:1):(y<10*x?2:3);
    else if (y<23*x) bin=4;
    else if (y<38*x) bin=5;
    else if (x>819 || y<80*x) bin=6;
  }
  u8 angle=dx<0?(dy<0?24+bin:23-bin):(dy<0?7-bin:8+bin);
  /* $8844 keeps the pursuing class off the cardinal axes. */
  if (a->kind==5) {
    if (!(angle&7)) ++angle;
    else if ((angle&7)==7) --angle;
  }
  angle=((angle+1)>>1)&15;
  const s8 *v=wave[a->kind==5];
  a->vx=v[angle];
  a->vy=v[(angle+12)&15];
}

static void forest_step(void)
{
  const ForestRecord *records=(const ForestRecord *)(lake_actors+176*32);
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    ForestActor *a=&woodland[i];
    StageEnemy *e=&enemies[i];
    if (!a->kind) continue;
    /* A defeat leaves the record consumed. $5BF7 releases a live
     * object when its center crosses the outer camera bounds. */
    if (!e->alive && a->tick!=255) { a->kind=0; continue; }
    s16 x=e->x+8-camera_x,y=e->y+48;
    if (x < -64 || x>=320 || y < -64 || y>=320) {
      visited[a->id]=0;
      e->alive=a->kind=0;
    }
  }
  for (u8 id=0;id<22;++id) {
    const ForestRecord *r=&records[id];
    if (visited[id]) continue;
    /* $55F4 loads two 16px columns beyond each edge. Warm the
     * interior once when resuming from a checkpoint in the forest. */
    s16 column=(r->x>>4)-(camera_x>>4);
    if (column < -3 || column>=19) continue;
    if (!forest_entry && column>=-1 && column<17) continue;
    s16 dx=stage_player.x-r->x;
    u8 i=0;
    while (i<STAGE_ENEMY_MAX && woodland[i].kind) ++i;
    if (i==STAGE_ENEMY_MAX) break;
    visited[id]=1;
    last_wave[i]=0;
    stage_player.slide_hit&=~(1u<<i);
    enemies[i]=(StageEnemy){r->x,r->y,0,0,r->hp,1,dx>0,0};
    ForestActor *a=&woodland[i];
    a->id=id;
    a->kind=r->kind;
    a->fx=a->fy=a->vx=a->vy=0;
    a->jump=a->pending=a->tick=a->turn=a->delay=a->frame=0;
    if (r->kind==4 || r->kind==5) {
      a->tick=255;
      enemies[i].alive=0;
    }
  }
  forest_entry=0;
}

/* $584D decrements the timer before motion. The update that reaches
 * zero already advances the pose, flight or jump before $C41C. */
static void forest_motion(void)
{
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    ForestActor *a=&woodland[i];
    StageEnemy *e=&enemies[i];
    if (a->kind && a->tick==255) {
      s16 dist=stage_player.x-e->x;
      if (dist < -80 || dist>=80) continue;
      a->tick=0;
      e->alive=1;
    }
    if (!e->alive) continue;
    if (e->hit_flash) {
      if (a->kind==6) a->pending=1;
      if (--e->hit_flash) continue;
    }
    u8 t=a->tick++;
    s16 dx=stage_player.x-e->x;
    if (a->kind==3) {
      a->frame=t>=6 && t<13;
      if (t==13) a->tick=0;
    } else if (a->kind==6) {
      a->frame=t<11?0:t<21?1:t<33?2:t<43?1:0;
      if (t==43) a->tick=0;
      if (!a->jump && a->pending) {
        /* $88C4 starts animation $23 when the damage latch is set. */
        a->pending=0;
        a->jump=1;
        a->vy=-128;
        a->turn=0;
      }
      if (!a->turn) { e->direction=dx>0; a->turn=30; }
      if (!a->jump) --a->turn;
      a->fx+=e->direction?12:-12;
      s16 x=e->x+(a->fx>>4);
      a->fx&=15;
      s16 floor=x>=0 && x+8<width?support(x+8):0;
      if (a->jump>1) {
        if (x>=0 && x+8<width) e->x=x;
        a->frame=a->jump<=8?3:4;
        ++a->jump;
        if (a->vy<40) a->vy+=8;
        if (!a->vy) a->vy=8;
        a->fy+=a->vy;
        s16 y=e->y+(a->fy>>4);
        a->fy&=15;
        if (a->vy>0 && floor && e->y+16<=floor && y+16>=floor) {
          y=floor-16;
          a->jump=a->turn=a->tick=a->frame=0;
        }
        e->y=y;
        continue;
      }
      if (a->jump) { a->jump=2; a->frame=3; }
      if (floor && floor>=e->y+8 && floor<=e->y+24) {
        e->x=x;
        /* STG2B half slopes, sampled at cell center. Keep the Q4
         * contact through the first jump step ($584D). */
        u16 col=(x+8)>>3;
        s16 q=((x+8)&7)*16+a->fx;
        s16 offset=0;
        if (col && col+1<width/8 && heights[col]==floor) {
          s16 left=heights[col-1],right=heights[col+1];
          if (left==floor+4 || right==floor-4) offset=41-(q>>1);
          else if (left==floor-4 || right==floor+4) {
            offset=(q>>1)-26;
            if (right==floor+2 && offset>32) offset=32;
          }
        }
        e->y=floor-16+(offset>>4);
        a->fy=offset&15;
      } else e->direction=!e->direction;
    } else {
      a->frame=t<3?0:t<5?1:t<8?2:1;
      if (t==9) a->tick=0;
      if (a->delay) { --a->delay; continue; }
      if (!a->turn) {
        if (!a->vx && !a->vy) a->delay=29;
        forest_aim(a,dx,stage_player.y-e->y);
        e->direction=a->vx>0;
        a->turn=a->delay && a->kind==5?0:30;
      }
      if (!a->delay && a->kind==5) --a->turn;
      a->fx+=a->vx;
      a->fy+=a->vy;
      e->x+=a->fx>>4;
      e->y+=a->fy>>4;
      a->fx&=15;
      a->fy&=15;
    }
  }
}
