/* STG2A $5652 and $861B. The entry flags select one of the two
 * vertical spawn strips. Y is relative to the site to keep Q4 signed. */
enum { JUMPER_FIRST=14, JUMPER_COUNT=14 };
static const u16 jump_sites[JUMPER_COUNT][2]={
  {152,2464},{120,2208},{40,2096},{152,1760},{120,1744},
  {120,1792},{168,1600},{168,1520},{72,1264},{152,1232},
  {152,1024},{72,688},{120,688},{120,384}
};
static u8 jump_state[JUMPER_COUNT],jump_phase[JUMPER_COUNT];
static s16 jump_vy[JUMPER_COUNT];

static void jumpers_reset(void)
{
  for (u8 i=0;i<JUMPER_COUNT;++i) {
    stage_enemies[JUMPER_FIRST+i].alive=0;
    jump_state[i]=0;
  }
}

static void jumpers_step(void)
{
  for (u8 i=0;i<JUMPER_COUNT;++i) {
    StageEnemy *f=stage_enemies+JUMPER_FIRST+i;
    s16 home=jump_sites[i][1];
    if (!jump_state[i]) {
      u8 rising=(0x12e1u>>i)&1;
      s16 strip=home-(camera_y&0xfff0)-(rising?272:16);
      if (strip<0 || strip>=32) continue;
      *f=(StageEnemy){0,0,jump_sites[i][0]*16,0,2,1,0,0};
      jump_state[i]=1;
      jump_phase[i]=0;
      jump_vy[i]=rising?-12:8;
    }
    if (!f->alive) continue;
    if (!f->hit_flash) {
      s16 delta=((s16)stage_player.y+16+camera_y-home)*16-f->right;
      if (jump_state[i]==1 && delta>=0 && delta<128) {
        jump_state[i]=2;
        jump_phase[i]=0;
        f->direction=(stage_player.x+8)*16>=f->left;
        jump_vy[i]=-96;
      } else {
        if (jump_state[i]==2) {
          s16 v=jump_vy[i]+6;
          jump_vy[i]=v>=36?30:v?v:1;
        }
        if (++jump_phase[i]==(jump_state[i]==1?14:7)) jump_phase[i]=0;
      }
      if (jump_state[i]==2) f->left+=f->direction?20:-20;
      f->right+=jump_vy[i];
    }
    f->x=(f->left>>4)-8;
    f->y=home+(f->right>>4)-camera_y-16;
    if (f->x< -40 || f->x>=280 || f->y< -48 || f->y>=304) f->alive=0;
  }
}

static u8 jumpers_draw(u8 last)
{
  for (u8 i=0;i<JUMPER_COUNT;++i) {
    StageEnemy *f=stage_enemies+JUMPER_FIRST+i;
    if (!f->alive || f->y<=24 || f->y>=240 || (f->hit_flash&1)) continue;
    u8 leap=jump_state[i]==2;
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=112+f->y;
    sat[1]=leap?0x0f00:0x0700;
    sat[2]=0xc000|(leap?1352+16*(jump_phase[i]>=3):1384+8*(jump_phase[i]>=8))|
           (leap && !f->direction?0x0800:0);
    sat[3]=128+f->x-(leap?8:0);
  }
  bios_sprlist[last].next=0;
  return last;
}
