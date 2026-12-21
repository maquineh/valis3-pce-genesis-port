/* STG2A terrain trajectories from $852D. Actor coordinates track the head.
 * The first header word is the spawn coordinate along the scrolling axis. */
#ifdef WATERFALL_ROOM
extern const u16 falls_storm[];
#define STORM_DATA falls_storm
enum { STORM_COUNT=2, STORM_FIRST=12, STORM_HEAD=1320, STORM_FLASH=944 };
#else
extern const u16 coast_storm[];
#define STORM_DATA coast_storm
enum { STORM_COUNT=6, STORM_FIRST=1, STORM_HEAD=ASCENT_TILE+320, STORM_FLASH=ASCENT_TILE+400 };
#endif
static u16 storm_pos[STORM_COUNT];
static u8 storm_tick[STORM_COUNT],storm_frame[STORM_COUNT];

static void storm_reset(void)
{
  for (u8 i=0;i<STORM_COUNT;++i) {
    stage_enemies[i+STORM_FIRST]=(StageEnemy){-64,-64,1,0,8,0,0,0};
    storm_pos[i]=storm_tick[i]=storm_frame[i]=0;
  }
}

static void storm_step(void)
{
  for (u8 i=0;i<STORM_COUNT;++i) {
    StageEnemy *f=stage_enemies+STORM_FIRST+i;
    const u16 *record=STORM_DATA+4*i;
#ifdef WATERFALL_ROOM
    s16 dy=(s16)record[0]-camera_y;
    if (!f->hp || dy< -160 || dy>272) { f->alive=0; continue; }
    /* Keep a stunned actor attached to the terrain during vertical scroll. */
    if (f->hit_flash) f->y=f->right-camera_y;
#else
    s16 dx=stage_player.x+8-(s16)record[0];
    if (!f->hp || dx< -224 || dx>224) { f->alive=0; continue; }
#endif
    f->alive=1;
    if (f->hit_flash) continue;
    const u16 *point=STORM_DATA+4*STORM_COUNT+record[1]+2*storm_pos[i];
    f->x=point[0]-8;
#ifdef WATERFALL_ROOM
    f->right=point[1]-512-120;
    f->y=f->right-camera_y;
#else
    f->y=point[1]-120;
#endif
    if (++storm_pos[i]==record[2]) storm_pos[i]=record[3];
    u8 t=storm_tick[i]++;
    if (storm_tick[i]==240) { storm_tick[i]=0; f->left=0; }
    if (t<180) storm_frame[i]=((t+f->left)>>3)&1;
    else {
      u8 k=t-180;
      while (k>=6) k-=6;
      storm_frame[i]=2+(k>>1);
      s16 x=stage_player.x-f->x,y=stage_player.y-f->y;
      if (x>=-11 && x<=11 && y>=16 && y<=132 && !stage_combat.invulnerable &&
          !stage_combat.game_over && !stage_player.slide_timer) {
        stage_combat.hp=stage_combat.hp>3?stage_combat.hp-3:0;
        stage_combat.invulnerable=60;
        if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
      }
    }
  }
}

static u8 storm_draw(u8 last,s16 scroll_x,s16 lift)
{
  /* Each row encodes offsets from the anchor, pattern index, and V-flip. */
  static const u8 bolts[][6]={{1,0,3,2,1,128},{0,3,2,3,2,1},{2,3,2,3,1,129}};
  for (u8 i=0;i<STORM_COUNT;++i) {
    StageEnemy *f=stage_enemies+STORM_FIRST+i;
    s16 x=f->x-scroll_x-8,y=f->y-8+lift;
    if (!f->alive || x<=-32 || x>=256 || y<=-128 || y>=224) continue;
    u8 frame=storm_frame[i];
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=128+y;
    sat[1]=0x0f00;
    sat[2]=0xc000|(f->hit_flash?STORM_FLASH:STORM_HEAD+(frame==1 || frame>=3?16:0));
    sat[3]=128+x;
    if (frame<2) continue;
    for (u8 j=0;j<6;++j) {
      s16 sy=y+32+16*j;
      if (sy<=-16 || sy>=224) continue;
      u8 part=bolts[frame-2][j];
      bios_sprlist[last].next=last+1;
      ++last;
      sat=(volatile u16 *)&bios_sprlist[last];
      sat[0]=128+sy;
      sat[1]=0x0500;
      sat[2]=0xc000|(1440+(part&3)*4)|((part&128)?0x1000:0);
      sat[3]=136+x;
    }
  }
  bios_sprlist[last].next=0;
  return last;
}
