/* Sector 424. Actor coordinates are feet-relative with the room origin
 * removed. Keep fixed-point projectile offsets local to their emitter. */
typedef struct { u16 x,y; u8 kind,hp; } KeepRecord;
typedef struct { u16 age; u8 kind,id,phase,anger,frame; } KeepActor;
typedef struct { s16 x,y,dy,vy; u8 age; } Seed;
static KeepActor guards[STAGE_ENEMY_MAX];
static Seed seeds[6];
static s8 seed_dx[6];
static u8 spent[28];

static void clear_guards(void)
{
  for (u8 i=0;i<28;++i) spent[i]=0;
  for (u8 i=0;i<STAGE_ENEMY_MAX;++i) guards[i].kind=enemies[i].alive=0;
  for (u8 i=0;i<6;++i) seeds[i].age=0;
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

static void tower_hurt(void)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.hp=stage_combat.hp>3?stage_combat.hp-3:0;
  stage_combat.invulnerable=60;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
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
    s16 dx=(s->x>>1)-stage_player.x,dy=s->y+(s->dy>>4)-stage_player.y;
    s16 x=s->x>>1,y=s->y+(s->dy>>4);
    if (++s->age>144 || x<0 || x>=512 || y<0 || y>=2560 ||
        (s->vy>0 && support(x,y-2,y))) { s->age=0; continue; }
    if (!stage_combat.invulnerable && !stage_player.slide_timer &&
        dx>=-4 && dx<=20 && dy>=-18 && dy<=20) {
      s->age=0;
      tower_hurt();
    }
  }
}

static void tower_step(void)
{
  if (room==2) return;
  const KeepRecord *records=(const KeepRecord *)(keep_actors+844*32);
  seeds_step();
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
        if (a->phase==8 && dx>=-22 && dx<=22 && dy>=-42 && dy<=16)
          tower_hurt();
        if (++a->phase>40) { a->phase=a->anger=0; a->age=0; }
        continue;
      }
      if (a->anger) {
        e->direction=dx>0;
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
        if (t==126 && dy>=-32 && dy<=12) {
          s16 reach=e->direction?dx:-dx;
          if (reach>=0 && reach<=60) tower_hurt();
        }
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
