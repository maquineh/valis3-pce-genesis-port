/* STG5A alternate sprite bank. Ground and air handlers use separate room-local RNG sequences. */
#include "story_font.h"
extern const u16 glames[];
static u8 boss_pose,spell,warning,duel,clearing;
static u16 attack_age,notice;
typedef struct { s16 x,y,vx,vy; } GlamesShot;
/* Four volleys cover the longest diagonal flight across the arena.
 * A new cast can start while earlier waves are still on screen. */
typedef struct { GlamesShot bolts[8]; u8 mask,kind; } GlamesVolley;
static GlamesVolley volleys[4];
static u8 latest,opening;

static void glames_reset_shots(void)
{
  for (u8 j=0;j<4;++j) volleys[j].mask=0;
  latest=3;
}
/* Window at $A000 overwrites pose tiles 1280..1293. Use the gap after Plane A. */
enum { DUEL_WINDOW=0xd000, BOSS_FONT=1344, BOSS_HP=20, BOSS_SPARK=STAGE_ITEM_TILE+ITEM_TILE_COUNT };

static void glames_load(void)
{
  /* Separate the HUD spark from the shared projectile at tile 971. */
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(BOSS_SPARK*32)|VRAM_W;
  vdp_data_32=0x000d0000;
  vdp_data_32=0x000c0000;
  vdp_data_32=0x00dfd000;
  vdp_data_32=0xdcfffcd0;
  vdp_data_32=0x00dfd000;
  vdp_data_32=0x000c0000;
  vdp_data_32=0x000d0000;
  vdp_data_32=0;
  const u16 *tiles=glames+16+19*81;
  bios_dma_xfer_word_ram(to_vdp_addr(816*32),(u8 *)tiles,144*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  /* The last poses and projectiles straddle a 128 KiB DMA source bank.
   * Restart at the boundary so the VDP cannot wrap into module code. */
  const u16 *src=tiles+144*16;
  u16 dest=976*32, words=368*16;
  u32 bank_words=(0x20000UL-((u32)src&0x1ffffUL))>>1;
  if (words>bank_words) {
    bios_dma_xfer_word_ram(to_vdp_addr(dest),(u8 *)src,(u16)bank_words);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    dest+=(u16)bank_words*2;
    src+=bank_words;
    words-=(u16)bank_words;
  }
  bios_dma_xfer_word_ram(to_vdp_addr(dest),(u8 *)src,words);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u8 i=0;i<sizeof(caption_font)/8;++i) {
    vdp_ctrl_32=to_vdp_addr((BOSS_FONT+i)*32)|VRAM_W;
    for (u8 y=0;y<8;++y) {
      u32 bits=0;
      for (u8 j=0;j<8;++j) bits=(bits<<4)|((caption_font[i][y]&(64>>j))?15:14);
      vdp_data_32=bits;
    }
  }
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(DUEL_WINDOW>>10);
}

static void glames_text(u8 page)
{
  static const char *const lines[][3]={
    {"NIZETTI","ONLY YUKO CAN PASS WITH","THE SWORD OF VALIS."},
    {"NIZETTI","GLAMES IS AHEAD. BEWARE!","LEETHUS GIVES HIM POWER"},
    {"NIZETTI","OVER FIRE, ICE AND LIGHTNING.","BE CAREFUL, YUKO!"},
    {"","GLAMES HAS FALLEN.","STAGE 5 CLEAR"}
  };
  warning=page;
  if (!page) { vdp_ctrl_16=VDP_REG_WIN_VPOS; return; }
#ifdef VALIS3_PAL
  notice=140;
#else
  notice=168;
#endif
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=to_vdp_addr(DUEL_WINDOW)|VRAM_W;
  for (u8 y=0;y<7;++y) {
    const char *line=y&1?lines[page-1][y>>1]:"";
    for (u8 x=0;x<32;++x) {
      u8 c=x>=2 && *line?*line++:' ';
      vdp_data_16=0xe000|(BOSS_FONT+c-' ');
    }
  }
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
}

static u8 glames_parts(u8 last,u8 pose,s16 x,s16 y,u8 mirror)
{
  const u16 *p=glames+16+81*pose;
  u16 count=*p++;
  while (count-- && last<52) {
    u16 pos=*p++,tile=*p++;
    s16 dx=(s8)(pos>>8),sy=y+(s8)pos;
    s16 sx=x+(mirror?-16-dx:dx);
    if (sx<=-16 || sx>=256 || sy<=-16 || sy>=224) continue;
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=128+sy;
    sat[1]=0x0500;
    /* Like MD $68..$6A, shots follow the caster's normal and hit banks. */
    sat[2]=0xc000|tile|(mirror?0x800:0);
    sat[3]=128+sx;
  }
  bios_sprlist[last].next=0;
  return last;
}

static void glames_hurt(u8 damage)
{
  if (stage_combat.invulnerable || stage_player.slide_timer || stage_combat.game_over) return;
  stage_combat.invulnerable=90;
  stage_combat.hp=stage_combat.hp>damage?stage_combat.hp-damage:0;
  if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
  engine_audio_command(CMD_PLAY_SFX,CITY_SFX_HURT);
}

/* $6140 patterns $16..$18, Q4 positions relative to the arena.
 * The upper 32 PCE scanlines are cropped in the planet room. */
static void glames_cast(StageEnemy *e)
{
  static const s8 vx[]={32,22,0,-22,-32,22,0,-22};
  static const s8 vy[]={0,-22,-32,-22,0,22,32,22};
  s16 dir=e->direction?1:-1;
  latest=(latest+1)&3;
  GlamesVolley *v=volleys+latest;
  u8 cast=v->kind=spell;
  v->mask=cast==2?255:1;
  for (u8 i=0;i<(cast==2?8:1);++i) {
    GlamesShot *b=v->bolts+i;
    b->x=(e->x+8-1280+(cast==2?0:24*dir))*16;
    b->y=(e->y+16-(cast==2?70:56))*16;
    b->vx=dir*(cast==2?vx[i]:40);
    b->vy=cast==2?vy[i]:0;
  }
  engine_audio_command(CMD_PLAY_SFX,CITY_SFX_MAGIC);
}

static void glames_projectiles(GlamesVolley *v,u8 advance)
{
  u8 cast=v->kind;
  static const u8 radius[]={32,16,6};
  s16 px=(stage_player.x+8-1280)*16;
  u8 low=stage_player.grounded && (bios_joy1_hold&PAD_DOWN);
  s16 py=(stage_player.y-(low?0:8))*16;
  for (u8 i=0;i<8;++i) {
    if (!(v->mask&(1u<<i))) continue;
    GlamesShot *b=v->bolts+i;
    if (advance) {
      b->x+=b->vx;
      b->y+=b->vy;
    }
    if (b->x< -256 || b->x>=272*16 || b->y<0 || b->y>=224*16) {
      v->mask&=~(1u<<i);
      continue;
    }
    s16 dx=b->x-px,dy=b->y-py;
    if (((dx<0?-dx:dx)>>4)<=radius[cast]+3 &&
        ((dy<0?-dy:dy)>>4)<=radius[cast]+(low?14:22))
      glames_hurt(4-cast);
  }
}

#include "aim_angle.h"
static GlamesShot orbs[6];
static u8 orbit_mask,orb_frame[6];
static u16 orbit_tick;

/* $9C1B fills slots 10..15. Each locks its own bearing once at $9D68. */
static void glames_orbs(StageEnemy *e)
{
  static const s8 offset[]={-32,-32,-16,16,32,32};
  static const s8 height[]={32,64,80,80,64,32};
  static const s8 wave[]={0,12,22,29,32,29,22,12,0,-12,-22,-29,-32,-29,-22,-12};
  u16 t=orbit_tick++;
  for (u8 i=0;i<6;++i) {
    GlamesShot *b=orbs+i;
    u8 mask=1u<<i;
    if (t==i) {
      orbit_mask|=mask;
      b->x=(e->x+8-1280+(e->direction?-offset[i]:offset[i]))*16;
      b->y=(e->y+16-height[i])*16;
      orb_frame[i]=0;
    }
    if (!(orbit_mask&mask)) continue;
    if (t!=i && ++orb_frame[i]==6) orb_frame[i]=0;
    s16 x=(stage_player.x+8-1280)*16,y=(stage_player.y+16)*16;
    u16 launch=30+17*i;
    if (t==launch) {
      u8 a=((tower_angle(x-b->x,y-b->y)+1)>>1)&15;
      b->vx=wave[a];
      b->vy=wave[(a+12)&15];
    } else if (t>launch) {
      b->x+=b->vx;
      b->y+=b->vy;
      if (b->x< -256 || b->x>=272*16 || b->y< -256 || b->y>=240*16) {
        orbit_mask&=~mask;
        continue;
      }
    }
    s16 dx=b->x-x,dy=b->y-y+24*16;
    if (dx>=-112 && dx<=112 && dy>=-416 && dy<=416) glames_hurt(3);
  }
}

/* $9B1E. Actions end on their own timers, independent of rendering. */
static u8 ground_action,retaliation;
static u16 action_tick;
static GlamesShot flight;
static u8 new_course;

static void glames_ground(StageEnemy *e,const u8 *frames)
{
  static const u8 length[]={64,142,178,58};
  if (retaliation>=5 && (!action_tick || (ground_action==2 && action_tick>=89))) {
    retaliation=4;
    if (knight_random()&32) {
      retaliation=0;
      ground_action=2;
      spell=0;
      action_tick=0;
    }
  }
  if (!action_tick) {
    if (spell!=0) ground_action=knight_random()>>6;
    e->direction=stage_player.x>e->x;
  }
  u16 t=action_tick++;
  if (!ground_action) {
    boss_pose=frames[t<48?t:t-48];
    if (t) {
      e->left+=e->direction?1:-1;
      if (e->left<2608) e->left=2608;
      if (e->left>3008) e->left=3008;
      e->x=e->left>>1;
    }
  } else {
    boss_pose=t<45?frames[123+t]:0;
    if (ground_action==2) {
      if (t>=45) boss_pose=t<120?frames[t+3]:10;
      if (t==77) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_SWORD);
      if (t==88) { glames_cast(e); glames_projectiles(volleys+latest,0); }
    } else if (ground_action==1 && t==22) glames_hurt(3);
    else if (ground_action==3 && t==23) {
      orbit_tick=0;
      glames_orbs(e);
    }
  }
  if (action_tick==length[ground_action]) {
    action_tick=0;
    spell=1;
  }
}

/* $9C6C, targets relative to the visible room. */
static void glames_air(StageEnemy *e,const u8 *frames)
{
  static const u8 tx[]={32,80,176,224,32,224,32,224,32,80,176,224};
  static const u8 ty[]={128,128,128,128,160,160,192,192,224,224,224,224};
  static const s8 wave[3][16]={
    {0,6,11,14,16,14,11,6,0,-6,-11,-14,-16,-14,-11,-6},
    {0,9,16,22,24,22,16,9,0,-9,-16,-22,-24,-22,-16,-9},
    {0,12,22,29,32,29,22,12,0,-12,-22,-29,-32,-29,-22,-12}
  };
  u16 t=action_tick++;
  if (!t) spell=(knight_random()&64)?2:0;
  if (action_tick==60) action_tick=0;
  boss_pose=spell?(t<45?frames[168+t]:11):frames[48+t];
  if (t==(spell?22:42)) {
    glames_cast(e);
    glames_projectiles(volleys+latest,0);
  }
  if (new_course) {
    u8 i=(knight_random()*12)>>8;
    u8 speed=knight_random()&7;
    const s8 *v=wave[speed<2?0:speed==7?2:1];
    u8 a=((tower_angle(tx[i]*16-flight.x,ty[i]*16-flight.y)+1)>>1)&15;
    flight.vx=v[a];
    flight.vy=v[(a+12)&15];
    new_course=0;
  } else {
    flight.x+=flight.vx;
    flight.y+=flight.vy;
    e->x=1272+(flight.x>>4);
    e->y=(flight.y>>4)-16;
    if (!((attack_age-1)&15)) e->direction=stage_player.x>e->x;
    new_course=(flight.vx<0?flight.x<512:flight.x>=3840) ||
               (flight.vy<0?flight.y<2048:flight.y>=3840);
  }
}

static void glames_step(void)
{
  StageEnemy *e=enemies;
  if (!duel || !e->alive || warning) return;
  for (u8 j=0;j<4;++j) if (volleys[j].mask) glames_projectiles(volleys+j,1);
  if (orbit_mask) glames_orbs(e);
  if (e->hit_flash>6) return;
  const u8 *frames=(const u8 *)(glames+16+19*81+128*64);
  ++attack_age;
  if (opening) glames_ground(e,frames);
  else glames_air(e,frames);
}

static u8 glames_draw(void)
{
  StageEnemy *e=enemies;
  u8 last=3;
  if (duel && e->alive)
    last=glames_parts(last,boss_pose,e->x+8-camera_x,e->y+16,!e->direction);
  if (orbit_mask && e->alive) for (u8 i=0;i<6;++i) {
    if (orbit_mask&(1u<<i))
      last=glames_parts(last,orb_frame[i]<2?17:18,orbs[i].x>>4,orbs[i].y>>4,0);
  }
  if (e->alive) for (u8 j=0;j<4;++j) {
    GlamesVolley *v=volleys+((latest-j)&3);
    if (!v->mask) continue;
    for (u8 i=0;i<8;++i) {
      if (!(v->mask&(1u<<i))) continue;
      GlamesShot *b=v->bolts+i;
      last=glames_parts(last,14+v->kind,b->x>>4,b->y>>4,b->vx<0);
    }
  }
  if (!warning) for (u8 i=0;i<e->hp && last<63;i+=2) {
    last=stage_items_sprite(last,8+i*4,8,ITEM_SPARK,256);
    bios_sprlist[last].tile=BOSS_SPARK;
  }
  return last;
}
