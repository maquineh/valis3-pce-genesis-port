/* Sector 424. Actor coordinates are feet-relative with the room origin
 * removed. Keep fixed-point projectile offsets local to their emitter. */
typedef struct { u16 x,y; u8 kind,hp; } KeepRecord;
typedef struct { u16 age; u8 kind,id,phase,anger,frame; } KeepActor;
typedef struct { s16 x,y,dy,vy; u8 age; } Seed;
static KeepActor guards[STAGE_ENEMY_MAX];
static Seed seeds[6];
typedef struct { s16 x,y; s8 dx; u8 pose; } KeepBolt;
static KeepBolt bolts[4];
static s8 seed_dx[6];
static u8 spent[28];

/* Template offsets 4..11 are relative to the feet, in Y/X order.
 * $C2E8/$C33F test contact. $C45C tests weapon overlap separately. */
typedef struct { s8 y,x; u8 h,w; } KeepBox;
typedef struct { KeepBox contact,target; u8 damage; } KeepBody;

static const KeepBody *tower_body(u8 kind)
{
  const KeepBody *b=(const KeepBody *)(keep_actors+844*32+28*6);
  return &b[kind?kind-2:0];
}

static u8 tower_damage(u8 kind)
{
  u8 amount=tower_body(kind)->damage;
  return amount+cham;
}

static u8 tower_overlap(s16 x,s16 y,const KeepBox *b,s16 px,s16 py,s16 w,s16 h)
{
  s16 dx=x+b->x-px,dy=y+b->y-py;
  w+=b->w;
  h+=b->h;
  return dx>=-w && dx<=w && dy>=-h && dy<=h;
}

static u8 keep_slide(u8 i,s16 px,s16 py)
{
  return tower_overlap(enemies[i].x+8,enemies[i].y+16,&tower_body(guards[i].kind)->contact,
                       px+8,py+8,3,8);
}

static u8 low_pose(void)
{
  return stage_player.grounded && (bios_joy1_hold&PAD_DOWN);
}

static u8 keep_contact(u8 i,s16 px,s16 py)
{
  const KeepBody *b=tower_body(guards[i].kind);
  if (enemies[i].hit_flash || !tower_overlap(enemies[i].x+8,enemies[i].y+16,&b->contact,
                                            px+8,py-(low_pose()?0:8),3,low_pose()?14:22)) return 0;
  return tower_damage(guards[i].kind);
}

static u8 keep_target(u8 i,s16 left,s16 right,s16 y,s16 h)
{
  const KeepBox *b=&tower_body(guards[i].kind)->target;
  s16 x=enemies[i].x+8+b->x,dy=enemies[i].y+16+b->y-y;
  return x+b->w>=left && x-b->w<=right && dy>=-h-b->h && dy<=h+b->h;
}

static void clear_guards(void)
{
  for (u8 i=0;i<28;++i) spent[i]=0;
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) guards[i].kind=enemies[i].alive=0;
  for (u8 i=0;i<6;++i) seeds[i].age=0;
  for (u8 i=0;i<4;++i) bolts[i].dx=0;
}

static void scatter(StageEnemy *e)
{
  for (u8 j=0;j<4;++j) {
    for (u8 i=0;i<6;++i) if (!seeds[i].age) {
      Seed *s=&seeds[i];
      s->age=1;
      s->x=(e->x+8)*2;
      s->y=e->y-16;
      s->dy=0;
      s->vy=j<2?-128:-112;
      seed_dx[i]=(j&1)?(j<2?-2:-3):(j<2?2:3);
      break;
    }
  }
}

static void tower_hurt(u8 kind)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  u8 amount=tower_damage(kind);
  stage_combat.hp=stage_combat.hp>amount?stage_combat.hp-amount:0;
  stage_combat.invulnerable=91; /* decremented by combat later this tick */
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
}

/* $8C56 emits effect 5 at frame $3C with 30 updates remaining.
 * $6140 starts 48px forward and 33px above the feet. */
static void fire_bolt(const StageEnemy *e)
{
  for (u8 i=0;i<4;++i) if (!bolts[i].dx) {
    KeepBolt *b=&bolts[i];
    b->x=2*(e->x+8)+(e->direction?96:-96);
    b->y=e->y-17;
    b->dx=e->direction?3:-3;
    b->pose=0;
    return;
  }
}

static void bolts_step(void)
{
  const KeepBox box={0,0,8,4};
  for (u8 i=0;i<4;++i) {
    KeepBolt *b=&bolts[i];
    if (!b->dx) continue;
    b->x+=b->dx;
    if (++b->pose==3) b->pose=0;
    s16 x=b->x>>1;
    if (x<camera_x-16 || x>=camera_x+272 || b->y<camera_y-16 || b->y>=camera_y+240)
      b->dx=0;
    else if (tower_overlap(x,b->y,&box,stage_player.x+8,stage_player.y-(low_pose()?0:8),
                           3,low_pose()?14:22)) tower_hurt(0);
  }
}

static void seeds_step(void)
{
  for (u8 i=0;i<6;++i) {
    Seed *s=&seeds[i];
    if (!s->age) continue;
    s->x+=seed_dx[i];
    if (s->vy<40) s->vy+=8;
    if (!s->vy) s->vy=8;
    s->dy+=s->vy;
    s16 x=s->x>>1,y=s->y+(s->dy>>4);
    if (++s->age>144 || x<0 || x>=512 || y<0 || y>=2560 ||
        (s->vy>0 && support(x,y-2,y))) { s->age=0; continue; }
    if (!stage_combat.invulnerable && !stage_player.slide_timer &&
        tower_overlap(x,y,&tower_body(0)->contact,stage_player.x+8,stage_player.y-(low_pose()?0:8),3,low_pose()?14:22)) {
      s->age=0;
      tower_hurt(0);
    }
  }
}

static void tower_step(void)
{
  if (room==2) return;
  const KeepRecord *records=(const KeepRecord *)(keep_actors+844*32);
  seeds_step();
  bolts_step();
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    StageEnemy *e=&enemies[i];
    KeepActor *a=&guards[i];
    if (!a->kind) continue;
    if (!e->alive) { a->kind=0; continue; }
    s16 x=e->x+8-camera_x,y=e->y+16-camera_y;
    if (x < -64 || x>=320 || y < -96 || y>=288) {
      spent[a->id]=0;
      a->kind=e->alive=0;
    }
  }
  for (u8 id=room?26:0;id<(room?28:26);++id) {
    const KeepRecord *r=&records[id];
    if (spent[id]) continue;
    s16 x=r->x-(room?512:0),sx=x-camera_x,sy=r->y-camera_y;
    if (sx < -48 || sx>=304 || sy < -48 || sy>=256) continue;
    u8 i=0;
    while (i<STAGE_ENEMY_MAX && guards[i].kind) ++i;
    if (i==STAGE_ENEMY_MAX) break;
    spent[id]=1;
    stage_player.slide_hit&=~(1u<<i);
    enemies[i]=(StageEnemy){x,r->y,x-24,x+24,r->hp,1,sx<128,0};
    KeepActor *a=&guards[i];
    a->id=id;
    a->kind=r->kind;
    a->age=a->phase=a->anger=0;
    a->frame=r->kind==3?42:r->kind==4?51:56;
  }
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) {
    StageEnemy *e=&enemies[i];
    KeepActor *a=&guards[i];
    if (!e->alive) continue;
    if (e->hit_flash) { a->anger=1; continue; }
    s16 dx=stage_player.x-e->x,dy=stage_player.y-e->y;
    u16 t=a->age++;
    if (a->kind==3) {
      /* $856C waits 240 ticks, then animation $1B emits four seeds. */
      if (t<240) {
        u8 k=t+1;
        while (k>=31) k-=31;
        a->frame=k<8?42:k<16?43:k<23?44:43;
      } else {
        a->frame=t<244?46:t<248?47:t<281?48:t<285?47:46;
        if (t==248) scatter(e);
        if (t==286) a->age=0;
      }
      continue;
    }
    if (a->kind==4) {
      if (a->phase) {
        a->frame=a->phase<8?54:55;
        /* $8B5A checks the second command of $1E, still pose $36.
         * Its post-windup window is wider than the activation box. */
        if (a->phase==7) {
          s16 reach=dx-(e->direction?16:-16);
          if (reach>-192 && reach<192 && dy>-272 && dy<240) {
            tower_hurt(a->kind);
            e->direction=!e->direction;
            e->left=e->x-24;
            e->right=e->x+24;
            a->anger=0;
          }
        }
        if (++a->phase==40) { a->phase=0; a->age=0; }
        continue;
      }
      if (a->anger) {
        e->direction=dx>=0;
        if (dx>-20 && dx<20 && dy>=-32 && dy<32) {
          a->phase=1;
          a->frame=54;
          continue;
        }
      }
      if (t==55) a->age=0;
      u8 k=t==55?0:t+1;
      a->frame=k<16?51:k<28?52:k<44?53:52;
    } else {
      if (!a->phase) {
        if (!a->anger && (dx < -64 || dx>=64)) { a->age=0; continue; }
        a->phase=1;
      }
      if (t>=120) {
        a->frame=t<126?59:60;
        if (t==128) fire_bolt(e);
        if (t>=158) { a->age=1; a->frame=56; }
        continue;
      }
      if (!(t&15)) e->direction=dx>0;
      u8 k=t;
      while (k>=46) k-=46;
      a->frame=k<13?56:k<23?57:k<36?58:57;
      if (!t) continue;
    }
    if (!(t&1) || (a->kind==4 && a->anger)) {
      s16 nx=e->x+(e->direction?1:-1);
      u16 h=nx<0 || nx>496?0:room?garden(nx+8):support(nx+8,e->y+10,e->y+22);
      if (!h || nx<0 || nx>496 || (a->kind==4 && !a->anger && (nx<e->left || nx>e->right))) {
        e->direction=!e->direction;
        if (a->kind==4) a->anger=0;
      } else { e->x=nx; e->y=h-16; }
    }
  }
}
