/* STG2A records 13,15,17,19,25,27. Terrain trajectories from $852D.
 * Actor coordinates follow the head. The record itself is anchored at ground level. */
extern const u16 coast_storm[];
static u16 storm_pos[6];
static u8 storm_tick[6],storm_frame[6];

static void storm_reset(void)
{
  for (u8 i=0;i<6;++i) {
    stage_enemies[i+1]=(StageEnemy){-64,-64,1,0,8,0,0,0};
    storm_pos[i]=storm_tick[i]=storm_frame[i]=0;
  }
}

static void storm_step(void)
{
  for (u8 i=0;i<6;++i) {
    StageEnemy *f=stage_enemies+1+i;
    const u16 *record=coast_storm+4*i;
    s16 dx=stage_player.x+8-(s16)record[0];
    if (!f->hp || dx< -224 || dx>224) { f->alive=0; continue; }
    f->alive=1;
    if (f->hit_flash) continue;
    const u16 *point=coast_storm+24+record[1]+2*storm_pos[i];
    f->x=point[0]-8;
    f->y=point[1]-120;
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

static u8 storm_draw(u8 last,s16 lift)
{
  /* Each row encodes offsets from the anchor, pattern index, and V-flip. */
  static const u8 bolts[][6]={{1,0,3,2,1,128},{0,3,2,3,2,1},{2,3,2,3,1,129}};
  for (u8 i=0;i<6;++i) {
    StageEnemy *f=stage_enemies+1+i;
    s16 x=f->x-camera_x-8,y=f->y-8+lift;
    if (!f->alive || x<=-32 || x>=256 || y<=-128 || y>=224) continue;
    u8 frame=storm_frame[i];
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=128+y;
    sat[1]=0x0f00;
    sat[2]=0xc000|(ASCENT_TILE+(f->hit_flash?400:320+(frame==1 || frame>=3?16:0)));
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
