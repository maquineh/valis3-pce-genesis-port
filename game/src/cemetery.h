/* Sector 544. Keep world positions in pixels and use camera-relative
 * Q4 only for moving objects. A room is wider than signed Q4 allows. */
typedef struct { u16 x; u8 y,kind,hp,damage; } GraveSite;
typedef struct { u16 tile; s8 x,y; u8 w,h; } GravePiece;
typedef struct {
  SkullMotion skull;
  s16 x,y;
  u16 tick;
  u8 kind,id,hp,flip,frame,flash,phase,timer;
} GraveActor;
static const GraveSite *sites;
static const GravePiece *parts;
static GraveActor grave[8];
static u8 loaded[28];
static u16 site_count;

static void cemetery_load(void)
{
#if defined(VALIS3_PAL) && defined(STG4B_GUARDIAN_ROOM)
  /* STAGE4B3 has exactly 192 height samples. Use the fixed offset
   * to leave room for the SAT write before the PAL display edge. */
  const u16 *data=(const u16 *)(heights+192);
#else
  const u16 *data=(const u16 *)(heights+width/8);
#endif
#if !defined(VALIS3_PAL) || !defined(STG4B_GUARDIAN_ROOM)
  site_count=data[1];
#endif
  parts=(const GravePiece *)(data+2+data[0]);
  sites=(const GraveSite *)(parts+(sector==584?34:sector==624?28:15)*8);
  const u8 *art=(const u8 *)(data+2);
  u16 words=data[0];
  if (sector==584) {
    bios_dma_xfer_word_ram(to_vdp_addr(448*32),art,192*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    bios_dma_xfer_word_ram(to_vdp_addr(762*32),art+192*32,192*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    art+=384*32;
    words-=384*16;
  }
  if (sector==624) {
    bios_dma_xfer_word_ram(to_vdp_addr(762*32),art,192*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    art+=192*32;
    words-=192*16;
  }
  bios_dma_xfer_word_ram(to_vdp_addr(976*32),art,words);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
}

static void cemetery_reset(void)
{
  for (u8 i=0;i<28;++i) loaded[i]=0;
  for (u8 i=0;i<8;++i) grave[i].kind=0;
  stage_enemies[0].alive=stage_enemies[1].alive=0;
}

static void cemetery_spawn(void)
{
  s16 shift=((s16)zone_base-(s16)camera_x)*16;
  zone_base=camera_x;
  for (u8 i=0;i<STG4A_SWORDS;++i) if (swords[i].life) swords[i].x+=shift;
  for (u8 i=0;i<STG4A_SHOTS;++i) if (column_shots[i].active) column_shots[i].x+=shift;
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    if (!a->kind) continue;
    s16 x=a->x-camera_x;
    if (x < -64 || x>=320 || a->y < -96 || a->y>=288) {
      loaded[a->id]=0;
      a->kind=0;
    } else if (sector!=544 || a->kind==6) a->skull.x+=shift;
  }
  for (u8 id=0;id<site_count;++id) {
    const GraveSite *r=&sites[id];
    s16 x=r->x+8-camera_x;
    if (loaded[id] || x < -48 || x>=304) continue;
    u8 i=0;
    while (i<8 && grave[i].kind) ++i;
    if (i==8) break;
    loaded[id]=1;
    GraveActor *a=&grave[i];
    a->x=r->x+8;
    a->y=r->y;
    a->kind=r->kind;
    a->id=id;
    a->hp=r->hp;
    a->tick=a->frame=a->flash=a->phase=a->timer=0;
    a->flip=x>128;
    a->skull=(SkullMotion){x*16,r->y*16,0,0,0,0,0};
    for (u8 j=0;j<STG4A_SWORDS;++j) swords[j].overlap&=~(1u<<i);
  }
}

static void grave_column(GraveActor *a)
{
  if (a->timer) --a->timer;
  if (a->hp<200) {
    a->hp=212;
    a->phase=3;
    a->timer=120;
  }
  if (a->phase==3) {
    a->frame=a->timer>109?45:a->timer>98?47:a->timer>87?48:49;
    if (!a->timer) { a->phase=0; a->timer=60; a->tick=11; a->frame=48; }
    return;
  }
  if (!a->phase && a->timer>46 && a->timer<60 && a->frame>=47) {
    a->frame=a->timer>53?48:47;
    return;
  }
  if (!a->timer) {
    static const s8 offsets[]={18,-18,18};
    for (u8 i=0;i<STG4A_SHOTS;++i) if (!column_shots[i].active) {
      ColumnShot *s=&column_shots[i];
      s->x=(a->x-camera_x+offsets[a->phase])*16;
      s->y=(a->y-36+a->phase*16)*16;
      s->vx=a->phase==1?-32:32;
      s->active=1;
      break;
    }
    if (++a->phase==3) a->phase=0;
    a->timer=120;
  }
  a->frame=a->tick<5 || a->tick==11?45:46;
  if (++a->tick==12) a->tick=0;
}

static void cemetery_step(void)
{
  cemetery_spawn();
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    if (!a->kind) continue;
    if (a->flash) { --a->flash; continue; }
    s16 dx=stage_player.x+8-a->x;
    u16 t=a->tick;
    switch (a->kind) {
    case 3:
      a->frame=41;
      if (!t && (dx < -48 || dx>=48)) break;
      if (!t) a->phase=a->y<sites[a->id].y;
      if (t && t<=27) a->y+=3;
      if (t>=59 && t<=140-a->phase) --a->y;
      ++a->tick;
      if (a->tick==142-a->phase) a->tick=0;
      break;
    case 4:
      a->frame=t<5 || t==23?42:t>=11 && t<17?43:44;
      if (++a->tick==24) a->tick=0;
      break;
    case 5:
      grave_column(a);
      break;
    case 6:
      stg4a_skull_step(&a->skull,stage_player.x+8-camera_x,stage_player.y+16);
      a->x=camera_x+(a->skull.x>>4);
      a->y=a->skull.y>>4;
      if (!a->skull.awake) break;
      a->flip=a->skull.vx<0;
      a->frame=t<5?51:52;
      if (++a->tick==10) a->tick=0;
      break;
    default:
      /* $928B and $929E alternate a 60-tick discharge and 90 idle. */
      if (!t && a->kind==8) a->flip=dx>=0;
      a->frame=t<60?(a->kind==7?59:55)+((t>>1)&3):0;
      if (++a->tick==150) a->tick=0;
    }
  }
  for (u8 i=0;i<STG4A_SHOTS;++i) {
    ColumnShot *s=&column_shots[i];
    if (!s->active) continue;
    s->x+=s->vx;
    if (s->x < -256 || s->x>4352) s->active=0;
  }
}

#include "desert.h"
#include "caves.h"

static void cemetery_hits(void)
{
  static const s8 cy[]={-24,0,-40,-16,-32,-48,-16,0,-24,-4,-16,-16,-24,-16,-8,-24,-8};
  static const u8 rh[]={24,0,40,12,64,80,12,0,16,6,16,12,22,12,6,24,8},rw[]={16,0,16,12,4,6,16,0,12,10,16,12,10,12,6,16,32};
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    if (!a->kind || !a->frame || a->flash) continue;
    if (sector==544 && (a->kind==4 ||
        (a->kind==6 && a->skull.pause) || (a->kind==5 && a->phase==3))) continue;
    u8 k=sector==584?a->kind+5:sector==624?a->kind+9:a->kind-3;
    s16 x=a->x+(k==4?4:k==5?-8:k==15?2:k==16?8:0),y=a->y+cy[k];
    if ((k==2 || k==3 || (k>=6 && k<15)) && !(k==12 && a->phase==2)) {
      for (u8 j=0;j<STG4A_SWORDS;++j) {
        Stage4aSword *s=&swords[j];
        if (!s->life || !stg4a_within((x-camera_x)*16,s->x,rw[k]+2) ||
            !stg4a_within(y*16,s->y,rh[k]+22)) continue;
        a->flash=s->freeze?24:10;
        a->hp=a->hp>s->damage?a->hp-s->damage:0;
        if (!a->hp) a->kind=0;
        break;
      }
    }
    if (a->flash) continue;
    s16 dx=x-stage_player.x-8,dy=y-stage_player.y+8;
    if (dx>=-rw[k]-3 && dx<=rw[k]+3 && dy>=-rh[k]-22 && dy<=rh[k]+22)
      stg4a_player_damage(&stage_combat,sites[a->id].damage);
  }
}
