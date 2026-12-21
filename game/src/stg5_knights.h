static u16 knight_seed;
static u8 knight_recovery[KNIGHT_COUNT];
static u8 knight_frame[KNIGHT_COUNT],knight_age[KNIGHT_COUNT],knight_block[KNIGHT_COUNT];
/* $7A06. Keep a room-local stream so draws by other modules do not
 * depend on the frame rate or how often this gallery was visited. */
static u8 knight_random(void)
{
  u16 triple=knight_seed+knight_seed+knight_seed;
  u16 sum=(triple&255)+129;
  u8 low=(triple>>8)+(triple&255)+(sum>>8);
  knight_seed=(sum<<8)|low;
  return low;
}

static u8 knight_defends(void)
{
  return !(knight_random()&0x22);
}

/* $9A4B selects animations $1A..$1C for the shared $8F80 handler.
 * left stores the center in half pixels, right the initial center. */
static void knights(void)
{
  for (u8 i=0;i<KNIGHT_COUNT;++i) {
    StageEnemy *e=enemies+i;
    if (!e->alive || e->hit_flash) continue;
    if (e->y+16<knight_camera_y-16 || e->y+16>knight_camera_y+288) continue;
    s16 dx=2*(stage_player.x+8)-e->left;
    if (dx < -384 || dx>=384) continue;
    u8 age=knight_age[i];
    if (age==159) {
      knight_recovery[i]=0;
      age=0; /* Return to idle pose before resuming the chase. */
    } else if (!age) {
      if (dx < -128 || dx>=128) continue;
      e->direction=dx>=0;
    } else if (knight_block[i]) {
      if (!--knight_block[i]) { age=90; knight_recovery[i]=90; }
      else {
        knight_frame[i]=knight_block[i]>64?46:47;
        continue;
      }
    } else if (age<120) {
      if (stage_combat.attack_flash && knight_defends()) {
        knight_block[i]=68;
        knight_frame[i]=46;
        continue;
      }
      if (!(tick&15)) e->direction=dx>=0;
      s16 next=e->left+(e->direction?1:-1);
      if (knight_floor(next>>1,e->y+16)) e->left=next;
      e->x=(e->left>>1)-8;
    }
    u8 t=age-knight_recovery[i];
    while (t>=56) t-=56;
    knight_frame[i]=age>=127?45:age>=120?44:t<17?41:t<28?42:t<45?43:42;
    knight_age[i]=age+1;
  }
}

static u8 gallery_target(u8 i,s16 l,s16 r,s16 top,s16 bottom)
{
  StageEnemy *e=enemies+i;
#ifdef TOWER_ROOM
  if (i>=8) return l<=e->x+20 && r>=e->x-4 && top<=e->y+12 && bottom>=e->y-12;
  if (i>=6) return l<e->x+20 && r>e->x-4 && top<e->y+14 && bottom>e->y-30;
  if (i>=KNIGHT_COUNT) return l<e->x+16 && r>e->x && top<e->y+16 && bottom>e->y;
#else
  if (final_room) {
    /* Both STG5A boss records center the 32x64 target 64px above
     * the feet. The standing blade crosses 32px above Yuko's feet. */
    if (bottom-top==16) { top-=16; bottom-=16; }
    return l<=e->x+24 && r>=e->x-8 && top<=e->y-16 && bottom>=e->y-80;
  }
  if (i>=2) return l<e->x+12 && r>e->x+4 && top<e->y+28 && bottom>e->y-12;
#endif
  return !knight_block[i] && l<e->x+20 && r>e->x-4 && top<e->y+14 && bottom>e->y-30;
}

static u8 gallery_contact(u8 i,s16 x,s16 y,u8 normal)
{
  StageEnemy *e=enemies+i;
#ifdef TOWER_ROOM
  if (i>=8) return !fly_wait[i-8] && x>=e->x-15 && x<=e->x+15 && y>=e->y-26 && y<=e->y+42?3:0;
  if (i>=KNIGHT_COUNT) return gallery_target(i,x,x+16,y,y+16)?(i>=6?4:3):0;
#else
  if (final_room) {
    u8 low=stage_player.grounded && (bios_joy1_hold&PAD_DOWN);
    s16 dx=x-e->x,dy=y-(low?0:8)-(e->y-48);
    s16 height=low?46:54;
    return dx>=-19 && dx<=19 && dy>=-height && dy<=height?2:0;
  }
  if (i>=2) return gallery_target(i,x,x+16,y,y+16)?3:0;
#endif
  if (knight_block[i]) return 0;
  s16 reach=knight_frame[i]==45?64:12;
  s16 center=e->x+8;
  return y<e->y+14 && y+16>e->y-30 && x<center+(e->direction?reach:12) &&
         x+16>center-(e->direction?12:reach)?5:0;
}

static u8 draw_knights(void)
{
  static const u16 tiles[]={0,36,72,120,168,228,276};
  static const u8 widths[]={48,48,64,64,80,64,32};
  static const u8 origins[]={16,16,32,32,16,16,14};
  u8 last=3;
  bios_sprlist[last].next=0;
  for (u8 i=0;i<KNIGHT_COUNT;++i) {
    StageEnemy *e=enemies+i;
    s16 x=e->x+8-knight_camera_x;
    s16 feet=e->y+16-knight_camera_y;
    if (feet<=0 || feet>=272) continue;
    if (!e->alive || x< -64 || x>=320 || (e->hit_flash&1)) continue;
    u8 pose=knight_frame[i]-41,w=widths[pose],flip=!e->direction;
    u16 tile=KNIGHT_TILE+tiles[pose];
    x-=flip?w-origins[pose]:origins[pose];
    for (u8 row=0;row<(pose==6?1:2);++row) {
      for (u8 col=0;col<w;col+=32) {
        u8 width=w-col>32?32:w-col;
        bios_sprlist[last].next=last+1;
        volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
        sat[0]=128+feet-(pose==6?32:48)+32*row;
        sat[1]=((width/8-1)<<10)|(row?0x100:0x300);
        sat[2]=0xc000|tile|(flip?0x800:0);
        sat[3]=128+x+(flip?w-col-width:col);
        tile+=width>>(row?2:1);
      }
    }
  }
  return last;
}
