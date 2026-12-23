/* Native slots $0ee7, $0ef3, $0eff. Slot type 11 at 680 resolved
 * to pattern 1004 in the frame 2613 replay. Bits 0..2 reserved. */
typedef struct { u16 x; u8 y, kind; } RoofStar;
static const RoofStar roof_stars[] = {
  {248,160,ITEM_SMALL_MP}, {392,128,ITEM_POWER}, {520,112,ITEM_SMALL_MP},
  {680,112,ITEM_SMALL_MP}, {744,112,ITEM_FIRE}, {840,128,ITEM_LARGE_MP},
  {936,112,ITEM_SMALL_MP}, {1032,112,ITEM_SMALL_MP}, {1272,128,ITEM_LARGE_MP},
  {1384,128,ITEM_POWER}, {1480,128,ITEM_HEAL}, {1640,96,ITEM_1UP}
};
#define STAR_COUNT (sizeof(roof_stars)/sizeof(roof_stars[0]))
_Static_assert(STAR_COUNT <= 13, "STG1A pickup flags");

/* Optional launcher input, not an inventory write. The game validates a
 * screen coordinate against the previous frame and consumes it once. */
static volatile u16 roof_pointer;
static u16 roof_spell_hits;
static s8 roof_spell_dir;
static u8 roof_freeze;

extern const u8 res_roof_spells[];
/* Room 3 uses star rewards exclusively, so the room 0 pickup bank
 * can hold the two native fire frames. */
enum { FIRE_TILE=STG1A_ITEM_TILE, SPELL_TILE=1229, CAST_TOP=1233,
       REWARD_TILE=1408, CAST_FEET=1444 };
_Static_assert(CAST_FEET+8 <= STAGE1A_CLOCK_BASE, "Fire pose overlaps clock");
/* Native SAT relative to the charge input. Four poses at 1,5,9,37.
 * Four independently steering flames appear on frame 54. */
enum { RELEASE = 54, CAST_END = 70 };
typedef struct { s16 x,y; u8 angle,active; } RoofFlame;
static RoofFlame flames[4];
static u8 cast_frame, fire_age, pose_loaded, spell_owner;
static u8 fire_tiles_pending;
extern const u8 res_party_spells[];
static s8 spell_vx[4],spell_vy[4];

static u16 roof_open;
static u8 reward_kind[STAR_COUNT];
/* Roll once per open. Keep progression stars fixed and leave the boss
 * RNG alone. Timing and position vary the supply rolls between runs. */
static u8 roof_supply(u8 kind,u16 x)
{
  if (kind!=ITEM_SMALL_MP) return kind;
  u16 roll=roof_random(campaign_clock ^ (x<<3) ^ roof_open);
  roll=(roll^(roll>>8))&7;
  if (!roll) return ITEM_HEAL;
  if (roll<=2) return ITEM_LARGE_MP;
  return kind;
}
static u8 reward_age[STAR_COUNT]; /* $2F23. Blink after 180, vanish at 240. */
static void roof_fire_tiles(void)
{
  stage1a_upload_word_ram_tiles(FIRE_TILE,res_roof_spells+128*10,8);
}
static void roof_spell_tiles(void)
{
  roof_open = 0;
  stage1a_upload_word_ram_tiles(REWARD_TILE,res_roof_spells,32);
  stage1a_upload_word_ram_tiles(SPELL_TILE,res_roof_spells+128*ITEM_FIRE,4);
  roof_fire_tiles();
  pose_loaded=255;
  cast_frame=fire_age=fire_tiles_pending=0;
}

static void roof_reward_upload(void)
{
  /* PAL can run two simulation ticks before VBlank. Latch the release
   * so the shared pickup tiles are refreshed even if age 1 was skipped. */
  if (fire_tiles_pending) {
    roof_fire_tiles();
    fire_tiles_pending=0;
  }
  if (fire_age && spell_owner!=YUKO) {
    u8 phase=spell_owner==CHAM?4:5+(((fire_age-1)>>1)&3);
    if (pose_loaded!=phase) {
      if (phase==4) stage1a_upload_word_ram_tiles(CAST_TOP,res_party_spells,12);
      else stage1a_upload_word_ram_tiles(CAST_TOP,res_party_spells+384+(phase-5)*512,16);
      pose_loaded=phase;
    }
  } else if (cast_frame && hero==YUKO) {
    u8 pose=cast_frame<5 ? 0 : cast_frame<9 ? 1 : cast_frame<37 ? 2 : 3;
    if (pose!=pose_loaded) {
      const u8 *src=res_roof_spells+48*32+pose*768;
      stage1a_upload_word_ram_tiles(CAST_TOP,src,16);
      stage1a_upload_word_ram_tiles(CAST_FEET,src+512,8);
      pose_loaded=pose;
    }
  }
}

static void roof_stars_step(s16 camera, s16 x, s16 feet, u8 *hp)
{
  if (roof_arena) return;
  u16 click = roof_pointer;
  roof_pointer = 0;
  u16 *taken = &campaign_items.collected[FILE_STAGE1A_MMD];
  for (u8 i=0; i<STAR_COUNT; ++i) {
    const RoofStar *s = &roof_stars[i];
    u16 bit = 8u << i;
    s16 screen = s->x-camera;
    if (*taken & bit) continue;
    if (roof_open & bit) {
      if (reward_age[i]<240) ++reward_age[i];
      if (reward_age[i]==240) continue;
    }
    if (screen < 0 || screen >= 320) continue;
    s16 dx = s->x-x, dy = feet-s->y;
    s16 mx = (s16)((click>>8)*2)-screen, my = (s16)(click&255)-s->y;
    u8 clicked = click && mx >= -10 && mx <= 10 && my >= -10 && my <= 10;
    u8 wave=party_contact_q4(s->x*16,s->y*16,8,8,0);
    if (!(roof_open & bit)) {
      if (clicked || wave) {
        roof_open |= bit;
        reward_kind[i]=roof_supply(s->kind,x);
        reward_age[i]=0;
      }
      continue;
    }
    if (dx < -15 || dx > 15 || dy < 1 || dy > 56) continue;
    *taken |= bit;
    apply_pickup(reward_kind[i],hp,&campaign_items.mana,&campaign_items.power,
                 &campaign_items.speed,&campaign_items.magic,&campaign_items.lives);
    engine_audio_command(CMD_PLAY_SFX,CITY_SFX_ITEM);
  }
}

static void roof_cast_pose(s16 x,s16 y,u8 flip,u8 *slot)
{
  /* Walk and crouch descriptors end eight pixels above the physics anchor. */
  y -= 8;
  stage1a_draw_sprite(CAST_TOP,x-16,y-48,32,32,3,flip,slot);
  stage1a_draw_sprite(CAST_FEET,x-16,y-16,32,16,3,flip,slot);
}

/* PCE $6673, $7A34 and $6295. Q4 positions, north = 0.
 * Odd thresholds from the 32-way slope table survive rounding to 16. */
static void roof_steer(RoofFlame *f,s16 dx,s16 dy)
{
  static const s8 sine[16]={0,18,33,44,48,44,33,18,0,-18,-33,-44,-48,-44,-33,-18};
  u32 a=dx<0?-dx:dx, b=dy<0?-dy:dy;
  u32 slope=(u32)b<<4;
  s8 sector=slope>=a*80u?4:slope>=a*23u?3:slope>=a*10u?2:slope>=a*3u?1:0;
  s8 desired=(dx<0?12:4)+((dx<0)==(dy<0)?sector:-sector);
  u8 delta=(desired-f->angle)&15;
  if (delta) f->angle=(f->angle+(delta<8?1:15))&15;
  f->x+=sine[f->angle];
  f->y+=sine[(f->angle+12)&15];
}

/* PCE $C4EA treats Cham's $ff as a status, not 255 damage.
 * Valna's four Q4 vectors reflect at the edges of the playfield. */
static void party_spell_step(s16 camera)
{
  u8 ice=spell_owner==CHAM;
  u8 live=0;
  for (u8 j=0;j<(ice?2:4);j++) {
    RoofFlame *f=flames+j;
    if (!f->active) continue;
    s16 sx=(f->x>>4)-camera;
    if (ice) {
      if (sx < -24 || sx>344) { f->active=0; continue; }
    } else {
      if ((sx<=16 && spell_vx[j]<0) || (sx>=304 && spell_vx[j]>0))
        spell_vx[j]=-spell_vx[j];
      if ((f->y<=64*16 && spell_vy[j]<0) || (f->y>=208*16 && spell_vy[j]>0))
        spell_vy[j]=-spell_vy[j];
    }
    f->x+=spell_vx[j];
    f->y+=spell_vy[j];
    live=1;
    for (u8 i=0;i<ROOF_COUNT+2;i++) {
      u8 flyer=i==ROOF_COUNT+1, boss=i==ROOF_COUNT;
      RoofActor *e=i<ROOF_COUNT?roof_actors+i:&roof_boss;
      if (ice && ice_ticks[i]) continue;
      s16 tx,ty;
      if (flyer) {
        if (roof_arena || !stage1a_type2.active || !stage1a_type2.hp ||
            stage1a_type2.hit_timer) continue;
        tx=stage1a_type2.x_q4>>4;
        ty=stage1a_type2.y_q4>>4;
      } else {
        if (!e->age || !e->hp || e->hit>8) continue;
        if (boss ? (!roof_arena || e->age<=60 || (roof_vanish>=60 && roof_vanish<180))
                 : roof_arena) continue;
        tx=e->x;
        ty=e->y-(boss?40:roof_spawn[i].guard?32:24);
      }
      s16 dx=(f->x>>4)-tx,dy=(f->y>>4)-ty;
      s16 rx=(ice?24:8)+(boss?16:12);
      s16 ry=(ice?8:16)+(boss?32:flyer?10:roof_spawn[i].guard?24:10);
      if (dx < -rx || dx>rx || dy < -ry || dy>ry) continue;
      roof_spell_hits|=1u<<i;
      if (ice) ice_ticks[i]=boss?90:255;
      else if (flyer) stage1a_flyer_damage(&stage1a_type2,2);
      else {
        e->hp=e->hp>2?e->hp-2:0;
        e->hit=18;
        if (boss) {
          roof_react=1;
          if (!e->hp) { roof_clear=1; roof_orb_time=0; }
        }
      }
    }
  }
  if (!live) fire_age=0;
}

static void roof_magic_step(s16 x,s16 y,s16 camera,u8 flip,u8 cast)
{
  static const u8 end[]={CAST_END,43,86}, release[]={RELEASE,27,70};
  if (cast_frame && ++cast_frame==end[hero]) cast_frame=0;
  u8 cost=hero==CHAM?3:4;
  if (cast && !cast_frame && !roof_clear && campaign_items.magic==ITEM_FIRE &&
      campaign_items.mana>=cost) {
    campaign_items.mana-=cost;
    engine_audio_command(CMD_PLAY_SFX,CITY_SFX_MAGIC);
    if (spell_owner!=hero) fire_age=0;
    spell_owner=hero;
    cast_frame=1;
    roof_spell_dir=flip?-1:1;
  }
  if (cast_frame==release[hero]) {
    if (hero==YUKO) fire_tiles_pending=1;
    fire_age=1;
    roof_spell_hits=0;
    static const s8 offsets[4]={10,4,-4,-10};
    static const s8 vx[]={59,-24,24,-59},vy[]={-24,-59,59,24};
    for (u8 j=0;j<4;j++) {
      if (hero==YUKO)
        flames[j]=(RoofFlame){(x+roof_spell_dir*offsets[j])*16,(y-64)*16,
                              roof_spell_dir>0 ? 4 : 12,1};
      else {
        u8 ice=hero==CHAM;
        spell_vx[j]=ice?(j?-48:48):vx[j];
        spell_vy[j]=ice?0:vy[j];
        flames[j]=(RoofFlame){(x+(ice?(j?-16:16):0))*16,(y-20)*16,0,!ice || j<2};
      }
    }
  } else if (!fire_age) return;
  else if (!++fire_age) {
    if (spell_owner!=YUKO) {
      for (u8 i=0;i<4;i++) flames[i].active=0;
      return;
    }
    fire_age=64;
  }
  if (spell_owner!=YUKO) { party_spell_step(camera); return; }
  u8 hits[4],remaining=0;
  /* Target selection precedes collision resolution for all four slots. */
  u8 boss_ready=roof_arena && (roof_vanish<60 || roof_vanish>=180) && roof_boss.age>60 && roof_boss.hit<=8;
  for (u8 j=0;j<4;j++) {
    RoofFlame *f = &flames[j];
    hits[j]=255;
    if (!f->active) continue;
    ++remaining;
    /* PCE $6673: orbit the caster while the boss is absent. Reacquire
     * from each sword's current position, within nine Q4 blocks. */
    s16 best=9, dx=x*16-f->x, dy=(y-64)*16-f->y;
    u8 target=255;
    for (u8 i=0;i<ROOF_COUNT+2;i++) {
      s16 tx,ty;
      if (i==ROOF_COUNT+1) {
        if (roof_arena || !stage1a_type2.active || !stage1a_type2.hp || stage1a_type2.hit_timer) continue;
        tx=stage1a_type2.x_q4;
        ty=stage1a_type2.y_q4;
      } else {
        RoofActor *e=i<ROOF_COUNT ? &roof_actors[i] : &roof_boss;
        if (!e->hp || !e->age ||
            (i==ROOF_COUNT ? !boss_ready : (roof_arena || e->hit>8))) continue;
        tx=i==ROOF_COUNT ? roof_boss_q4 : e->x*16;
        ty=(e->y-16)*16;
      }
      s16 a=tx-f->x,b=ty-f->y;
      s16 ax=a>>8,ay=b>>8;
      s16 dist=(ax<0?-ax:ax)+(ay<0?-ay:ay);
      if (dist<best) {best=dist; dx=a; dy=b; target=i;}
    }
    roof_steer(f,dx,dy);
    if (target==255 || (target==ROOF_COUNT && roof_boss.hit>8)) continue;
    s16 radius=target==ROOF_COUNT?256:192;
    if (dx>=-radius && dx<=radius && dy>=-256 && dy<=256) {
      hits[j]=target;
    }
  }
  for (u8 j=0;j<4;j++) {
    u8 target=hits[j];
    if (target==255) continue;
    if (target==ROOF_COUNT+1) {
      if (!stage1a_type2.hp || stage1a_type2.hit_timer) continue;
    } else {
      RoofActor *e=target<ROOF_COUNT ? &roof_actors[target] : &roof_boss;
      if (!e->hp || e->hit>8) continue;
    }
    {
      flames[j].active=0;
      --remaining;
      roof_spell_hits |= 1u<<target;
      if (target==ROOF_COUNT+1) stage1a_flyer_damage(&stage1a_type2,4);
      else {
        RoofActor *e=target<ROOF_COUNT ? &roof_actors[target] : &roof_boss;
        u8 damage=4;
        e->hp=e->hp>damage ? e->hp-damage : 0;
        e->hit=18;
        if (e==&roof_boss) roof_react=1;
        if (e==&roof_boss && !e->hp) {roof_clear=1; roof_orb_time=0;}
      }
    }
  }
  if (!remaining) fire_age=0;
}

static void roof_draw_magic(s16 camera, u8 *slot)
{
  u16 taken = campaign_items.collected[FILE_STAGE1A_MMD];
  if (!roof_arena) for (u8 i=0; i<STAR_COUNT; ++i) {
    const RoofStar *s = &roof_stars[i];
    if (taken & (8u<<i)) continue;
    if (roof_open & (8u<<i)) {
      u8 age=reward_age[i];
      if (age==240 || (age>=180 && (age&1))) continue;
      u8 kind=reward_kind[i];
      stage1a_draw_sprite(REWARD_TILE+4*kind,s->x-camera-8,s->y-8,16,16,
                          kind==ITEM_SMALL_MP || kind==ITEM_LARGE_MP ? 2 : 3,0,slot);
    } else
      stage1a_draw_sprite(STAGE1A_ACTION_TILE_BASE+36,s->x-camera-8,s->y-8,16,16,3,0,slot);
  }
  if (campaign_items.magic == ITEM_FIRE)
    stage1a_draw_sprite(SPELL_TILE,149,16,16,16,3,0,slot);
  if (!fire_age) return;
  for (u8 j=0;j<4;j++) {
    const RoofFlame *f=&flames[j];
    if (!f->active) continue;
    s16 left=(f->x>>4)-camera, top=f->y>>4;
    if (spell_owner==CHAM) {
      stage1a_draw_sprite(CAST_TOP,left-(j?8:24),top-8,32,16,3,j,slot);
      stage1a_draw_sprite(CAST_TOP+8,left+(j?-24:8),top-8,16,16,3,j,slot);
    } else if (spell_owner==VALNA)
      stage1a_draw_sprite(CAST_TOP,left-16,top-16,32,32,3,j&1,slot);
    /* A turn near x=2032 can cross the signed Q4 boundary at 2048.
     * Subtract the camera before converting to screen pixels. */
    else stage1a_draw_sprite(FIRE_TILE+(((fire_age-1)&32)?4:0),
                        ((s16)(f->x-camera*16)>>4)-8,top-16,16,16,3,
                        f->angle>8,slot);
  }
}
