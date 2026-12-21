/* STG5A $9A73 and $81C1. Two active slots cover the 224-line view.
 * Preserve health separately when the camera leaves a firing position. */
typedef struct {
  s16 x;
  u16 y;
  u8 angle,active;
  u16 age;
} TowerShot;

static const u16 *shooters;
static TowerShot missiles[6];
static u8 shooter_hp[5],shooter_pose[2];
enum { SHOOTER_TILE=976 };

static void reset_shooters(void)
{
  for (u8 i=0;i<5;++i) shooter_hp[i]=16;
  for (u8 i=0;i<6;++i) missiles[i].active=0;
  for (u8 i=6;i<8;++i) {
    enemies[i].left=-1;
    enemies[i].alive=0;
  }
}

static void launch(StageEnemy *e)
{
  for (u8 i=0;i<6;++i) {
    TowerShot *b=missiles+i;
    if (b->active) continue;
    b->x=(e->x+8+(e->direction?24:-24))*16;
    b->y=(e->y-21)*16;
    b->angle=e->direction?4:12;
    b->active=1;
    b->age=0;
    return;
  }
}

/* $6572 steers by at most one sixteenth of a turn every 16 ticks. */
static u8 tower_angle(s16 dx,s16 dy)
{
  u16 x=dx<0?-dx:dx,y=dy<0?-dy:dy;
  u8 bin=7;
  if (x && y<2048) {
    y<<=4;
    if (y<16*x) bin=y<6*x?(y<3*x?0:1):(y<10*x?2:3);
    else if (y<23*x) bin=4;
    else if (y<38*x) bin=5;
    else if (x>819 || y<80*x) bin=6;
  }
  return dx<0?(dy<0?24+bin:23-bin):(dy<0?7-bin:8+bin);
}

static void guide(TowerShot *b)
{
  u8 angle=tower_angle((stage_player.x+8)*16-b->x,stage_player.y*16-b->y);
  u8 delta=(((angle+1)>>1)-b->angle)&15;
  if (delta) b->angle=(b->angle+(delta<8?1:15))&15;
}

static void missile_step(void)
{
  static const s8 wave[16]={0,9,16,22,24,22,16,9,0,-9,-16,-22,-24,-22,-16,-9};
  for (u8 i=0;i<6;++i) {
    TowerShot *b=missiles+i;
    if (!b->active) continue;
    if (b->age && b->age<255 && !(b->age&15)) guide(b);
    ++b->age;
    b->x+=wave[b->angle];
    b->y+=wave[(b->angle+12)&15];
    s16 x=b->x>>4,y=b->y>>4;
    if (x< -16 || x>=272 || y+48<camera_y || y>=camera_y+240) {
      b->active=0;
      continue;
    }
    s16 dx=x-stage_player.x-8,dy=y-stage_player.y;
    if (!stage_combat.invulnerable && !stage_player.slide_timer &&
        dx> -11 && dx<11 && dy> -23 && dy<19) {
      b->active=0;
      stage_combat.hp=stage_combat.hp>4?stage_combat.hp-4:0;
      stage_combat.invulnerable=60;
      if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
      engine_audio_command(CMD_PLAY_SFX,CITY_SFX_HURT);
    }
  }
}

static u8 shooter_idle(void)
{
  if (camera_y<=(tower_data==tower1_data?1664:2208) ||
      enemies[6].left>=0 || enemies[7].left>=0) return 0;
  for (u8 i=0;i<6;++i) if (missiles[i].active) return 0;
  return 1;
}

static void shooters_step(void)
{
  missile_step();
  for (u8 i=6;i<8;++i) {
    StageEnemy *e=enemies+i;
    if (e->left<0) continue;
    shooter_hp[e->left]=e->hp;
    s16 y=e->y+16-camera_y;
    if (!e->hp || y<0 || y>=240) {
      e->alive=0;
      e->left=-1;
    }
  }
  for (u8 k=0;k<shooters[0];++k) {
    s16 feet=shooters[2+2*k],y=feet-camera_y;
    if (y<0 || y>=240 || !shooter_hp[k] || enemies[6].left==k || enemies[7].left==k) continue;
    u8 i=enemies[6].left<0?6:7;
    if (enemies[i].left>=0) continue;
    s16 x=shooters[1+2*k];
    enemies[i]=(StageEnemy){x-8,feet-16,k,0,shooter_hp[k],1,x<128,0};
    stage_player.slide_hit&=~(1u<<i);
  }
  for (u8 i=6;i<8;++i) {
    StageEnemy *e=enemies+i;
    if (!e->alive || e->hit_flash) continue;
    u16 t=e->right;
    if (!t || t==60) launch(e);
    e->direction=stage_player.x>=e->x;
    u16 phase=t>=60?t-60:t;
    u8 attack=phase<28;
    while (phase>=28) phase-=28;
    shooter_pose[i-6]=(attack?67:64)+(phase<7?0:phase<14?1:phase<21?2:1);
    e->right=t==299?0:t+1;
  }
}

static u8 draw_shooters(u8 last)
{
  for (u8 i=6;i<8;++i) {
    StageEnemy *e=enemies+i;
    if (!e->alive || (e->hit_flash&1)) continue;
    u16 tile=SHOOTER_TILE+24*(shooter_pose[i-6]-64);
    for (u8 j=0;j<2;++j) {
      bios_sprlist[last].next=last+1;
      volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
      sat[0]=128+e->y-camera_y-32+j*32;
      sat[1]=j?0x0d00:0x0f00;
      sat[2]=0xc000|(tile+16*j)|(e->direction?0:0x800);
      sat[3]=120+e->x;
    }
  }
  for (u8 i=0;i<6;++i) {
    TowerShot *b=missiles+i;
    if (!b->active) continue;
    u8 t=b->age&7;
    bios_sprlist[last].next=last+1;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
    sat[0]=104+(b->y>>4)-camera_y;
    sat[1]=0x0700;
    sat[2]=0xc000|(SHOOTER_TILE+144+(t<3?0:t<5?8:16))|((b->angle>8)?0x800:0);
    sat[3]=120+(b->x>>4);
  }
  return last;
}
