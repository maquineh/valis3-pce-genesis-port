/* STG5A alternate sprite bank. Pose lengths come from the disc. Attack selection and travel are estimated. */
#include "story_font.h"
extern const u16 glames[];
static u8 boss_pose,spell,warning,duel,clearing;
static u16 attack_age,notice;
typedef struct { s16 x,y,vx,vy; } GlamesShot;
static GlamesShot bolts[8];
static u8 cast,opening;
enum { BOSS_FONT=1344, BOSS_HP=20 };

static void glames_load(void)
{
  const u16 *tiles=glames+16+19*81;
  bios_dma_xfer_word_ram(to_vdp_addr(816*32),(u8 *)tiles,144*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(976*32),(u8 *)(tiles+144*16),368*16);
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
  vdp_ctrl_16=VDP_REG_WIN_ADDR|(BIOS_VDP_DEFAULT_WINDOW>>10);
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
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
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
    sat[2]=(pose<14?0xc000:pose==16?0xa000:0xe000)|tile|(mirror?0x800:0);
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
  cast=spell;
  shot_v=cast==2?255:1;
  for (u8 i=0;i<(cast==2?8:1);++i) {
    GlamesShot *b=bolts+i;
    b->x=(e->x+8-1280+(cast==2?0:24*dir))*16;
    b->y=(e->y+16-(cast==2?70:56))*16;
    b->vx=dir*(cast==2?vx[i]:40);
    b->vy=cast==2?vy[i]:0;
  }
  engine_audio_command(CMD_PLAY_SFX,CITY_SFX_MAGIC);
}

static void glames_projectiles(u8 advance)
{
  static const u8 radius[]={32,16,6};
  s16 px=(stage_player.x+8-1280)*16;
  u8 low=stage_player.grounded && (bios_joy1_hold&PAD_DOWN);
  s16 py=(stage_player.y-(low?0:8))*16;
  for (u8 i=0;i<8;++i) {
    if (!(shot_v&(1u<<i))) continue;
    GlamesShot *b=bolts+i;
    if (advance) {
      b->x+=b->vx;
      b->y+=b->vy;
    }
    if (b->x< -256 || b->x>=272*16 || b->y<0 || b->y>=224*16) {
      shot_v&=~(1u<<i);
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

static void glames_step(void)
{
  StageEnemy *e=enemies;
  if (!duel || !e->alive || warning) return;
  if (shot_v) glames_projectiles(1);
  if (orbit_mask) glames_orbs(e);
  if (e->hit_flash>6) return;
  s16 dx=stage_player.x-e->x;
  s16 distance=dx<0?-dx:dx;
  u16 t=attack_age++;
  const u8 *frames=(const u8 *)(glames+16+19*81+128*64);
  /* Grounded opening for the captured STG5A seed ($9B1E). */
  if (opening) {
    if (!t || t==178) e->direction=dx>0;
    if (t<45) boss_pose=frames[123+t];
    else if (t<120) boss_pose=frames[48+t-45];
    else if (t<178) boss_pose=10;
    else if (t<223) boss_pose=frames[123+t-178];
    else if (t<320) boss_pose=0;
    else if (t<365) boss_pose=frames[123+t-320];
    else if (t<378) boss_pose=0;
    else {
      if (t==378) e->direction=dx>0;
      boss_pose=frames[t<426?t-378:t-426];
      if (t&1) e->x+=e->direction?1:-1;
    }
    if (t==343) {
      orbit_tick=0;
      glames_orbs(e);
    }
    if (t==77) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_SWORD);
    if (t==88) {
      glames_cast(e);
      glames_projectiles(0);
    }
    if (t==200) glames_hurt(3);
    if (t==441) {
      opening=0;
      spell=0;
      attack_age=0;
    }
    return;
  }
  if (t<48) {
    e->direction=dx>0;
    boss_pose=frames[t];
    if (distance>22) e->x+=dx>0?2:-2;
    if (e->x<1300) e->x=1300;
    if (e->x>1496) e->x=1496;
  } else if (t<123) {
    boss_pose=frames[t];
    if (t==80) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_SWORD);
  } else if (t<168) {
    u8 rise=t<146?t-123:168-t;
    e->y=160-rise*2;
    boss_pose=t>=163?11:frames[t+45];
    if (e->x<1390) ++e->x;
    else if (e->x>1410) --e->x;
    if (t==145) e->direction=dx>0;
  } else {
    e->y=160;
    boss_pose=t<213?frames[t-45]:0;
    if (t==168) {
      glames_cast(e);
      glames_projectiles(0);
    }
    if (t>=236) { attack_age=0; spell=spell==2?0:spell+1; }
  }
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
  if (shot_v && e->alive) for (u8 i=0;i<8;++i) {
    if (!(shot_v&(1u<<i))) continue;
    GlamesShot *b=bolts+i;
    last=glames_parts(last,14+cast,b->x>>4,b->y>>4,b->vx<0);
  }
  if (!warning) for (u8 i=0;i<e->hp;i+=2)
    last=stage_items_sprite(last,8+i*4,8,ITEM_SPARK,256);
  return last;
}
