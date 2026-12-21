/* STG1A rooftops. Positions are world pixels, heights relative to PCE Y=512.
 * Spawn anchors come from docs/stg1a-rooftops.json. Attack intervals, damage
 * and patrols are provisional until the original AI is traced. */
#include "stage1a_roof_assets.h"

extern const u8 res_roof_map[], res_roof_floor[], res_roof_tiles[];
extern const u16 res_roof_boss_pal[];
extern const u8 res_roof_walk[], res_roof_pal[];

typedef struct {
  u16 trigger, x, feet;
  u8 hp, guard;
} RoofSpawn;

static const RoofSpawn roof_spawn[] = {
  {287,440,192,2,0}, {495,648,176,12,1}, {1039,1192,176,2,0},
  {1183,1336,192,2,0}, {1311,1464,208,12,1}
};
#define ROOF_COUNT (sizeof(roof_spawn) / sizeof(roof_spawn[0]))
typedef struct {
  s16 x, y;
  u16 age, hp, hit;
} RoofActor;
static RoofActor roof_actors[ROOF_COUNT], roof_boss;
extern const u8 res_roof_motion[];
static u8 roof_upload, roof_face, roof_cast, roof_hurt;
static u16 roof_phase, roof_rng;
/* PCE $7A06. The teleport consumes one additional result at $8336. */
static u16 roof_random(u16 seed)
{
  u16 t=seed*3, lo=t&255;
  return ((lo+129)<<8) | (((t>>8)+lo+(lo>=127))&255);
}
typedef struct { s16 x,y; u16 ticks; } RoofBurst;
static RoofBurst bursts[ROOF_COUNT+1];
static s16 roof_boss_q4;
static u8 roof_throw_ticks, roof_vanish, roof_react;
static u16 roof_clear, roof_invul, roof_arena;
static u8 ice_ticks[ROOF_COUNT+2]; /* actors, boss, flyer */
static s16 roof_orb_x, roof_orb_y, roof_orb_dx, roof_orb_q4;
static u16 roof_orb_time;
/* fire16d: breath starts at 2472, 2532, 2781, 2841. */
enum { GUARD_CYCLE=309, GUARD_GAP=60 };
static BeetleMotion roof_motion[ROOF_COUNT];
static s8 roof_dir[ROOF_COUNT];
typedef struct { s16 x,y; s8 dir; u8 age; } RoofFire;
static RoofFire roof_fire[4];

/* Native PCE palette 0 and 4. Four independent clocks in video frames. */
static u16 sky_tick, neon_tick, letter_tick, border_tick;
static u16 roof_light_color(const u16 *keys,u16 t)
{
  while (t>=keys[0]) keys+=2;
  return keys[1];
}

static void roof_lights(void)
{
  static const u16 rainbow[]={0xe60,0xee0,0x6e0,0xe0,0xe6,0xee,0x6e,0xe};
  static const u16 letters[]={
    8,0x444,30,0x222,38,0,48,0x222,62,0x444,80,0x666,100,0x888,124,0xaaa,
    152,0xccc,182,0xeee,212,0x888,240,0xeee,264,0xccc,284,0xce4,302,0x666,308,0x444};
  static const u16 border[]={
    8,0x222,16,2,26,4,40,6,58,8,84,12,114,14,174,0x222,182,14,242,0x222,
    280,14,306,12,328,10,346,8,360,6,370,4,378,2,430,0x222};
  /* Keep adjacent dither shades close even at peak brightness. */
  static const u16 sky[][2]={{0x206,0x42a},{0x206,0x408},{0x204,0x406},{0x204,0x404},
                             {0x404,0x204},{0x402,0x202}};
  u16 t=sky_tick;
  u8 k=t<12 || t==104?0:t<32?1:t<48?2:t<60?3:t<68?4:5;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(2)|CRAM_W;
  vdp_data_16=0x202;
  vdp_data_16=sky[k][0];
  vdp_data_16=sky[k][1];
  vdp_data_16=t<68?0:0x402;
  vdp_data_16=0xaa;
  t=neon_tick;
  for (u8 i=0;i<8;i++) {
    u8 lit=t<150 ? t>=15*i : t>=198 && t<262 && ((t-198)>>3)==i;
    vdp_data_16=lit?rainbow[i]:t>=278 && t<518?0xeee:0x222;
  }
  vdp_data_16=roof_light_color(letters,letter_tick);
  vdp_data_16=roof_light_color(border,border_tick);
  if (++sky_tick==165) sky_tick=0;
  if (++neon_tick==608) neon_tick=0;
  if (++letter_tick==308) letter_tick=0;
  if (++border_tick==430) border_tick=0;
}

static void roof_reset(void)
{
  for (u16 i=0; i<ROOF_COUNT; ++i) {
    roof_actors[i] = (RoofActor){0};
    roof_motion[i]=(BeetleMotion){0};
  }
  for (u8 i=0; i<4; ++i) roof_fire[i].age = 0;
  sky_tick=115;
  neon_tick=letter_tick=border_tick=0;
  roof_rng = 0xca4c;
  for (u8 i=0;i<=ROOF_COUNT;i++) bursts[i].ticks=0;
  roof_boss = (RoofActor){1992,192,0,80,0};
  roof_upload = roof_face = roof_cast = roof_hurt = 0;
  roof_phase = roof_throw_ticks = roof_vanish = roof_react = 0;
  roof_boss_q4 = 1992*16;
  for (u8 i=0;i<ROOF_COUNT+2;i++) ice_ticks[i]=0;
  roof_clear = roof_invul = roof_arena = roof_orb_time = 0;
}

extern const u8 res_roof_poses[];
typedef struct { u16 tile; s8 x,y; u8 w,h; } RoofPart;
#include "stage1a_roof_poses.h"

static void roof_draw_pose(u8 pose, s16 x, s16 y, u8 flip, u8 *slot)
{
  for (u8 i=0; i<7; ++i) {
    const RoofPart *p = &roof_poses[pose][i];
    if (!p->tile) break;
    s16 dx = flip ? -p->x-p->w : p->x;
    stage1a_draw_sprite(p->tile,x+dx,y+p->y,p->w,p->h,3,flip,slot);
  }
}

static void roof_meter_tiles(void)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(1269*32) | VRAM_W;
  for (u8 row=0; row<16; ++row) {
    u16 color = row==5 || row==11 ? 0x3333 : row==8 ? 0x4444 :
                row>5 && row<11 ? 0x8888 : 0xeeee;
    vdp_data_16 = color;
    vdp_data_16 = color;
  }
}

static void roof_hud(u8 hp, u8 charge)
{
  roof_lights();
  /* Replace guards and the first flyer in small VBlank transfers. */
  if (roof_arena && roof_upload < 9) {
    u16 k = roof_upload++;
    if (k < 5)
      stage1a_upload_word_ram_tiles(644+32*k, res_roof_tiles+(ROOF_FIRST+32*k)*32,
                                    k == 4 ? 16 : 32);
    else
      stage1a_upload_word_ram_tiles(1280+32*(k-5), res_roof_motion+(144+32*(k-5))*32, 32);
  }
  /* The boss flashes white on contact, retaining the silhouette. */
  if (roof_arena && (roof_boss.hit == 18 || roof_boss.hit == 15 ||
                     roof_boss.hit == 9 || roof_boss.hit == 6)) {
    u8 flash = roof_boss.hp && (roof_boss.hit == 18 || roof_boss.hit == 9);
    vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
    vdp_ctrl_32 = to_vdp_addr(32) | CRAM_W;
    for (u8 i=0; i<16; ++i)
      vdp_data_16 = flash && i ? 0xeee : res_roof_boss_pal[i];
  }
  const u16 *hud = (const u16 *)res_stage1a_room3_hud;
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(STAGE1A_WINDOW_ADDR + 2*128 + 8) | VRAM_W;
  for (u16 i=0; i<12; ++i)
    vdp_data_16 = 2*i < hp ? hud[4+i] : hud[0];
  vdp_ctrl_32 = to_vdp_addr(STAGE1A_WINDOW_ADDR + 3*128 + 8) | VRAM_W;
  for (u16 i=0; i<12; ++i)
    vdp_data_16 = 2*i < campaign_items.mana ? hud[44+i] : hud[0];
  for (u16 row=0; row<2; ++row) {
    vdp_ctrl_32 = to_vdp_addr(STAGE1A_WINDOW_ADDR + (4+row)*128 + 10) | VRAM_W;
    u16 width = 5 + 3*campaign_items.power;
    for (u16 i=0; i<=14; ++i) {
      if (i>=width) vdp_data_16 = i==width ? hud[95+40*row] : hud[0];
      else vdp_data_16 = width*charge >= (i+1)*STG1A_ACTION_CHARGE_MAX ?
                         (0x6000 | (1269+row)) : hud[85+40*row];
    }
  }
}

static void roof_palette(void)
{
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = to_vdp_addr(32) | CRAM_W;
  for (u8 i=0; i<16; ++i) vdp_data_16 = res_roof_boss_pal[i];
}

static void roof_piece_facing(u16 tile, u16 width, u16 height, u8 line,
                       s16 left, s16 top, u8 flip, u8 *slot)
{
  for (u16 j=0; j<height; j+=32) {
    u16 h = height-j > 32 ? 32 : height-j;
    for (u16 i=0; i<width; i+=32) {
      u16 w = width-i > 32 ? 32 : width-i;
      s16 offset = flip ? width-i-w : i;
      stage1a_draw_sprite(tile, left+offset, top+j, w, h, line, flip, slot);
      tile += (u16)(w*h) >> 6;
    }
  }
}

static void roof_piece(u16 tile, u16 width, u16 height, u8 line,
                       s16 left, s16 top, u8 *slot)
{
  roof_piece_facing(tile,width,height,line,left,top,0,slot);
}

#include "stage1a_party.h"

static u8 roof_hit(RoofActor *e, s16 x, s16 feet, u8 slide, u8 crouch, u8 guard, u8 half, u8 *hp)
{
  /* $2631/$2618 body offsets differ from $28D4/$28A2 attack
   * targets for the boss. Use the subpixel position while he moves. */
  u8 boss=e==&roof_boss;
  s16 ex=boss?roof_boss_q4:e->x*16;
  s16 ey=(e->y-(guard?24:12))*16+half*8;
  u8 touch=stage1a_body_overlap(ex-x*16,(boss?(e->y-36)*16:ey)-feet*16,
                               boss?16:12,boss?28:guard?22:10,slide,crouch);
  if (e->hit) --e->hit;
  /* $C7DD sets a ten-update lockout. The 18-tick flash continues
   * independently. $291F prevents a lingering whip hitting twice. */
  u8 locked=e->hit>(boss?8:0);
  u8 damage=locked?0:party_contact_q4(ex,boss?(e->y-40)*16:ey,
                                    boss?10:12,boss?24:guard?22:10,1);
  if (!damage && slide && touch) damage=3;
  if (!locked && damage) {
    if (boss && hero==CHAM && !slide) stage1a_wave.ticks=0;
    e->hp = e->hp > damage ? e->hp - damage : 0;
    e->hit = 18;
    return 1;
  }
  if (!slide && touch && !roof_invul && !locked) {
    u8 damage = (boss || guard) ? 3 : 2;
    *hp = *hp > damage ? *hp - damage : 0;
    roof_invul = e!=&roof_boss ? STG1A_PLAYER_HURT_TICKS : 75;
    return 1;
  }
  return 0;
}

static u8 roof_step(u16 x, u16 y, u8 slide, u8 crouch, u8 *hp, u16 camera)
{
  u8 hit = 0;
  if (roof_hurt) --roof_hurt;
  if (roof_invul) --roof_invul;
  u8 before = *hp;
  if (roof_clear) { ++roof_clear; return 0; }
  if (!roof_arena && x >= 1833) {
    roof_arena = 1;
    roof_palette();
    roof_orb_time = 0;
    stage1a_type2.active = 0;
  }
  if (roof_arena) {
    RoofActor *b = &roof_boss;
    if (ice_ticks[ROOF_COUNT]) {
      --ice_ticks[ROOF_COUNT];
      hit=roof_hit(b,x,y,slide,crouch,0,0,hp);
      if (!b->hp) { roof_clear=1; roof_orb_time=0; }
    } else {
      ++b->age;
      if (b->age > 60) {
        roof_rng=roof_random(roof_rng);
        /* PC Engine $2880/$2899. Approach to 80 px at 4/16 px per
         * update. Recovery pauses the animation and the approach. */
        /* PCE $82C2: after a hit, check the low two bits of the
         * frame counter at the next AI decision. States 3 and 4 fade
         * for 60 ticks, hide for 120 and reappear at an arena edge. */
        if (b->hit<=9 && !roof_throw_ticks && !roof_vanish && roof_react) {
          roof_react=0;
          if (!((b->age-61)&3)) {
            roof_vanish=240;
            roof_orb_time=roof_cast=0;
          }
        }
        if (roof_vanish) {
          if (b->hit<=9) --roof_vanish;
          if (roof_vanish==60) {
            roof_face=!(roof_rng&0x20);
            roof_rng=roof_random(roof_rng);
            b->x=roof_face?1808:2032;
            roof_boss_q4=b->x*16;
            roof_phase=0;
          }
          if (roof_vanish>=60 && roof_vanish<180) {
            if (b->hit) --b->hit;
            return 0;
          }
        } else if (b->hit<=9) {
          s16 gap=roof_boss_q4-(s16)(x*16);
          if (!roof_throw_ticks && (gap>80*16 || gap< -80*16)) {
            roof_face=gap<0;
            roof_boss_q4+=roof_face ? 4 : -4;
            b->x=roof_boss_q4>>4;
            u8 k=roof_phase&63;
            roof_orb_x=b->x+(roof_face ? -roof_orbit[k][0] : roof_orbit[k][0]);
            roof_orb_y=b->y+roof_orbit[k][1];
            roof_orb_q4=roof_orb_x*16+(roof_boss_q4&15);
            roof_orb_time=96;
            roof_cast=1+(roof_phase%30>=10)+(roof_phase%30>=20);
            ++roof_phase;
          } else {
            if (!roof_throw_ticks) {
              roof_face=gap<0;
              roof_orb_x=b->x+(roof_face?-8:8);
              roof_orb_y=b->y-78;
              roof_orb_dx=roof_face?1:-1;
              roof_orb_q4=roof_orb_x*16+(roof_boss_q4&15);
              roof_orb_time=86;
            }
            roof_cast=roof_throw_ticks<22?4:5;
            if (++roof_throw_ticks==87) {
              roof_throw_ticks=0;
              roof_phase=0;
            }
          }
        }
        hit = roof_hit(b,x,y,slide,crouch,0,0,hp);
        if (b->hit==18) roof_react=1;
        if (!b->hp) { roof_clear = 1; roof_orb_time = 0; }
      }
    }
  } else {
    for (u16 i=0; i<ROOF_COUNT; ++i) {
      const RoofSpawn *s = &roof_spawn[i];
      RoofActor *e = &roof_actors[i];
      if (!e->age) {
        if (s->guard ? x < s->trigger : !beetle_return(s->x,camera)) continue;
        e->x = s->x;
        roof_dir[i] = -1;
        roof_motion[i]=(BeetleMotion){.vx=x<s->x?-1:1};
        e->hp = s->hp;
      }
      if (!e->hp) continue;
      if (ice_ticks[i]) {
        --ice_ticks[i];
        hit |= roof_hit(e,x,y,slide,crouch,s->guard,roof_motion[i].half,hp);
        continue;
      }
      if (e->age < 65535) ++e->age;
      if (e->age==1) e->y = s->feet;
      if (s->guard) {
        /* Two successive plumes, 90 pixels apart at 1.5 px/update. */
        u16 phase = (u16)(e->age-1) % GUARD_CYCLE;
        if (!phase || phase==GUARD_GAP || phase>=GUARD_GAP+34)
          roof_dir[i] = x < e->x ? -1 : 1;
        if ((!phase || phase==GUARD_GAP) && x+190 > s->x && x < s->x+120) {
          for (u8 j=0; j<4; ++j) if (!roof_fire[j].age) {
            s8 dir = roof_dir[i];
            roof_fire[j] = (RoofFire){e->x+dir*17, e->y-53, dir, 1};
            break;
          }
        }
      } else if (!e->hit) {
        if (e->age>1) beetle_step(x,&e->x,&e->y,&roof_motion[i]);
        if (beetle_outside(e->x,e->y,camera)) {
          /* Only leaving the playfield resets age. A kill keeps it set. */
          e->age=0;
          e->hp=0;
          continue;
        }
      }
      hit |= roof_hit(e,x,y,slide,crouch,s->guard,roof_motion[i].half,hp);
    }
  }
  if (!roof_arena) for (u8 j=0; j<4; ++j) {
    RoofFire *f = &roof_fire[j];
    if (!f->age) continue;
    if (!(f->age & 1)) f->x += f->dir * 3;
    s16 dx = f->x - (s16)x, dy = f->y - (s16)y;
    if (++f->age > 150) f->age = 0;
    /* Native flame centre starts 25.5 px ahead and 37 px above
     * the feet. The sprite advances three pixels every other tick. */
    else if (!slide && !roof_invul &&
             stage1a_body_overlap(dx*16+f->dir*((f->age&1)?112:136),
                                  (dy+16)*16,12,4,0,crouch)) {
      *hp = *hp > 2 ? *hp - 2 : 0;
      roof_invul = STG1A_PLAYER_HURT_TICKS;
      /* Native flame continues past Yuko after contact. */
      hit = 1;
    }
  }
  if (roof_orb_time && roof_orb_time <= 86) {
    u8 flight = 86-roof_orb_time--;
    if (flight >= 9) {
      roof_orb_q4 += roof_orb_dx*30;
      roof_orb_x = (u16)roof_orb_q4 >> 4;
      ++roof_orb_y;
    }
  }
  if (roof_orb_time) {
    /* Slot 17 is anchored eight pixels below the SAT centre. */
    s16 dx = roof_orb_q4 - x*16, dy = roof_orb_y+8 - (s16)y;
    if (!slide && !roof_invul && stage1a_body_overlap(dx,dy*16,6,6,0,crouch)) {
      *hp = *hp > 2 ? *hp - 2 : 0;
      roof_invul = 75;
      hit = 2; /* PSG on contact, silent launch */
    }
  }
  if (*hp < before) roof_hurt = STAGE1A_ACTION_HURT_FRAME_COUNT;
  return hit;
}

static u8 roof_deaths(u8 flyer_hp)
{
  u8 killed=0;
  for (u8 i=0;i<=ROOF_COUNT;i++) {
    if (bursts[i].ticks) --bursts[i].ticks;
    if (i==ROOF_COUNT) {
      if (!flyer_hp || stage1a_type2.hp) continue;
      bursts[i]=(RoofBurst){stage1a_type2.x_q4>>4,(stage1a_type2.y_q4>>4)-24,24};
    } else {
      RoofActor *e=&roof_actors[i];
      if (e->hp || e->hit!=18) continue;
      e->hit=0;
      bursts[i]=(RoofBurst){e->x,e->y-(roof_spawn[i].guard?32:24),24};
    }
    killed=1;
  }
  return killed;
}

/* Native frozen palette blinks on alternate ticks below 60. */
static void roof_ice_palette(u8 first,u8 end,u8 ticks)
{
  if (ticks && (ticks>=60 || !(ticks&1)))
    while (first<end) bios_sprlist[first++].palette=1;
}

static void roof_draw(s16 camera, s16 player, u8 *slot)
{
  if (!roof_arena) {
    for (u8 i=0;i<=ROOF_COUNT;i++) {
      RoofBurst *b=&bursts[i];
      if (b->ticks)
        stage1a_draw_sprite(1280+16*((24-b->ticks)/4),b->x-camera-16,b->y-16,32,32,3,0,slot);
    }
    for (u16 i=0; i<ROOF_COUNT; ++i) {
      RoofActor *e = &roof_actors[i];
      if (!e->hp || (e->hit & 2)) continue;
      u8 first=*slot;
      if (roof_spawn[i].guard) {
        u16 phase = (u16)(e->age-1)%GUARD_CYCLE;
        u8 beat = phase<GUARD_GAP ? phase : phase-GUARD_GAP;
        u8 step = beat%34;
        s16 left = e->x-camera-16, top = e->y-56;
        u8 face = roof_dir[i] > 0;
        /* Native SAT 2407..2545. Both 34-tick cycles use a 10/7/10/7
         * cadence. Only the head changes between casting and idle. */
        if (step>=17 && step<27) {
          stage1a_draw_sprite(beat<34?668:764,left,top,32,16,3,face,slot);
          stage1a_draw_sprite(676,left,top+16,32,32,3,face,slot);
        } else if (beat<34) {
          if (step<10) roof_piece_facing(ROOF_BREATH,left,top,face,slot);
          else roof_piece_facing(ROOF_GUARD_BACK,left,top,face,slot);
        } else if (step<10) {
          stage1a_draw_sprite(764,left,top,32,16,3,face,slot);
          stage1a_draw_sprite(772,left,top+16,32,32,3,face,slot);
        } else roof_piece_facing(ROOF_GUARD,left,top,face,slot);
      } else {
        /* SAT 2176..2224. Patrol 384/416/448/416, then 416/392/416/424. */
        u8 pose=beetle_pose(roof_motion[i].air,e->age-1);
        s16 left=e->x-camera-16, top=e->y-40;
        u8 face=roof_motion[i].vx>0;
        if (pose==4) roof_piece_facing(ROOF_DIVE,left,top,face,slot);
        else if (pose==3) roof_piece_facing(ROOF_RISE,left,top,face,slot);
        else if (!pose) roof_piece_facing(ROOF_BAT_LAND,left,top,face,slot);
        else if (pose==2) roof_piece_facing(ROOF_BAT_STEP,left,top,face,slot);
        else roof_piece_facing(ROOF_BAT,left,top,face,slot);
      }
      roof_ice_palette(first,*slot,ice_ticks[i]);
    }
    roof_piece(ROOF_SIGN, 1536-camera, 104, slot);
    roof_piece(ROOF_SIGN, 1664-camera, 104, slot);
  } else if (roof_upload == 9 && roof_boss.hp &&
             (!roof_vanish || ((roof_vanish<60 || roof_vanish>=180) && (roof_vanish&1)))) {
    u8 first=*slot;
    s16 left = roof_boss.x-camera-24;
    s16 high = roof_boss.y-88-(roof_cast ? roof_cast-1 : 0);
    s16 hand = left-(roof_face ? 0 : 16);
    if (roof_cast == 1) roof_piece_facing(ROOF_CHANNEL, hand, high, roof_face, slot);
    else if (roof_cast == 2 || roof_cast == 3)
      roof_piece_facing(ROOF_CAST, hand, high, roof_face, slot);
    else if (roof_cast == 5)
      roof_piece_facing(ROOF_THROW,left+(roof_face ? 8 : -8),roof_boss.y-72,roof_face,slot);
    else roof_piece_facing(ROOF_BOSS,left,roof_boss.y-72,roof_face,slot);
    roof_ice_palette(first,*slot,ice_ticks[ROOF_COUNT]);
  }
  if (roof_orb_time)
    roof_piece(ROOF_ORB, roof_orb_x-camera-16, roof_orb_y-16, slot);
  if (!roof_arena) for (u8 j=0; j<4; ++j) {
    RoofFire *f = &roof_fire[j];
    if (!f->age) continue;
    u8 beat=(f->age-2)&7;
    if (beat>=5) roof_piece_facing(ROOF_FIRE, f->x-camera-24, f->y-16, f->dir > 0, slot);
    else if (beat>=3) roof_piece_facing(1376,48,32,3,f->x-camera-24,f->y-16,f->dir>0,slot);
    else roof_piece_facing(ROOF_FLAME, f->x-camera-24, f->y-16, f->dir > 0, slot);
  }
}
