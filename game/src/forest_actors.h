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
static u8 visited[22];

static void forest_reset(void)
{
  for (u8 i=0;i<22;++i) visited[i]=0;
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    woodland[i].kind=0;
    enemies[i].alive=0;
  }
}

/* $880D and $8844 use 16 directions with Q4 speeds 32 and 12.
 * Quantize the target slope to the nearest octant subdivision. */
static void forest_aim(ForestActor *a,s16 dx,s16 dy)
{
  static const s8 speed[2][5]={{0,12,22,29,32},{0,4,8,11,12}};
  s16 x=dx<0?-dx:dx,y=dy<0?-dy:dy;
  s16 lo=x<y?x:y,hi=x<y?y:x;
  u8 angle=lo*5<hi?0:lo*3<hi*2?1:2;
  if (x>y) angle=4-angle;
  if (a->kind==5 && !angle) angle=1;
  const s8 *v=speed[a->kind==5];
  a->vx=dx<0?-v[angle]:v[angle];
  a->vy=dy<0?-v[4-angle]:v[4-angle];
}

static void forest_step(void)
{
  const ForestRecord *records=(const ForestRecord *)(lake_actors+176*32);
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    ForestActor *a=&woodland[i];
    StageEnemy *e=&enemies[i];
    if (!a->kind) continue;
    if (!e->alive) { a->kind=0; continue; }
    s16 dx=e->x-stage_player.x;
    if (dx<-192 || dx>192 || e->y>240 || e->y<-64) {
      if (dx<-192 || dx>192) visited[a->id]=0;
      e->alive=a->kind=0;
    }
  }
  for (u8 id=0;id<22;++id) {
    const ForestRecord *r=&records[id];
    s16 dx=stage_player.x-r->x;
    if (visited[id] || dx<-164 || dx>164) continue;
    if ((r->kind==4 || r->kind==5) && (dx<-80 || dx>=80)) continue;
    u8 i=0;
    while (i<STAGE_ENEMY_MAX && woodland[i].kind) ++i;
    if (i==STAGE_ENEMY_MAX) break;
    visited[id]=1;
    stage_player.slide_hit&=~(1u<<i);
    enemies[i]=(StageEnemy){r->x,r->y,0,0,r->hp,1,dx>0,0};
    ForestActor *a=&woodland[i];
    a->id=id;
    a->kind=r->kind;
    a->fx=a->fy=a->vx=a->vy=0;
    a->jump=a->pending=a->tick=a->turn=a->delay=a->frame=0;
  }
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    ForestActor *a=&woodland[i];
    StageEnemy *e=&enemies[i];
    if (!e->alive) continue;
    if (e->hit_flash) {
      if (a->kind==6) a->pending=1;
      continue;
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
        a->fy=0;
        a->vy=-128;
        a->turn=0;
      }
      if (!a->turn) { e->direction=dx>0; a->turn=30; }
      if (!a->jump) --a->turn;
      a->fx+=e->direction?12:-12;
      s16 x=e->x+(a->fx>>4);
      a->fx&=15;
      s16 floor=x>=0 && x+8<width?support(x+8):0;
      if (a->jump) {
        if (x>=0 && x+8<width) e->x=x;
        a->frame=a->jump<=8?3:4;
        if (a->jump++>1) {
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
        }
        continue;
      }
      if (floor && floor>=e->y+8 && floor<=e->y+24) {
        e->x=x;
        e->y=floor-16;
      } else e->direction=!e->direction;
    } else {
      a->frame=t<3?0:t<5?1:t<8?2:1;
      if (t==9) a->tick=0;
      if (a->delay) { --a->delay; continue; }
      if (!a->turn) {
        if (!a->vx && !a->vy) a->delay=29;
        forest_aim(a,dx,stage_player.y-e->y);
        e->direction=a->vx>0;
        a->turn=30;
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
