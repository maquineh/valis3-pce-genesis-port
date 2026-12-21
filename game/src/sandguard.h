/* Record 0 in STG4B. The alternate sprite bank replaces the regular
 * actors only after the last page of the desert has scrolled into view. */
static u16 guard_tick;
static u8 guard_load,guard_pose,guard_clear,guard_shot;
static s16 guard_x;

/* $9756 runs the summoning pose for $012C updates. Six free
 * actor slots follow the guardian. Each type 9 has one hit point. */
typedef struct { u8 x,age; } RisingEnemy;
static RisingEnemy rising[6];
static u16 guard_seed;
static u8 summon_timer,summon_pose;

static void guard_summon(void)
{
  /* $7A06 followed by the high byte of a multiply by 13. */
  u16 v=guard_seed*3;
  u16 next=(v&255)+129;
  u8 random=(v>>8)+v+(next>>8);
  guard_seed=(next<<8)|random;
  u8 x=16+16*((random*13)>>8);
  if (x>=guard_x-32 && x<guard_x+32) return;
  for (u8 i=0;i<6;++i) if (!rising[i].age) {
    rising[i].x=x;
    rising[i].age=1;
    return;
  }
}

static s16 rise_y(u8 age)
{
  return age<=32?176:176-2*(age-32);
}

static void guard_minions(s16 px)
{
  for (u8 i=0;i<6;++i) {
    RisingEnemy *r=&rising[i];
    if (!r->age) continue;
    s16 y=rise_y(++r->age);
    if (y < -16) { r->age=0; continue; }
    for (u8 j=0;j<STG4A_SWORDS;++j) {
      Stage4aSword *s=&swords[j];
      if (s->life && stg4a_within(s->x,r->x*16,6) && stg4a_within(s->y,y*16,26)) {
        r->age=0;
        break;
      }
    }
    if (r->age && stg4a_within((px+8)*16,r->x*16,7) &&
        stg4a_within((stage_player.y-8)*16,y*16,26))
      stg4a_player_damage(&stage_combat,2);
  }
}

static void guard_begin(void)
{
  const u8 *header=(const u8 *)(sites+site_count);
  ice_art=header+4;
  guard_x=((header[0]<<8)|header[1])-width+256;
  guard_tick=0;
  guard_seed=0x7a16;
  for (u8 i=0;i<6;++i) rising[i].age=0;
  guard_load=0;
  guard_clear=0;
  guard_shot=0;
  guard_pose=0;
  ice_active=2;
  s16 shift=((s16)zone_base-(s16)(width-256))*16;
  zone_base=width-256;
  for (u8 i=0;i<STG4A_SWORDS;++i) {
    swords[i].x+=shift;
    swords[i].overlap=0;
  }
  for (u8 i=0;i<10;++i) sand[i].vx=0;
  stage_enemies[1]=(StageEnemy){guard_x-8,160,0,240,header[2],0,0,0};
}

static void guard_step(void)
{
  StageEnemy *boss=&stage_enemies[1];
  ColumnShot *shot=&column_shots[0];
  if (guard_load<16) {
    /* 31 tiles per blank, ending immediately before the SAT. */
    const u8 *art=ice_art+22*ICE_LIST;
    if (!guard_load) {
      bios_dma_xfer_word_ram(to_vdp_addr(448*32),art,24*16);
      asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    }
    u16 tile=guard_load*31;
    bios_dma_xfer_word_ram(to_vdp_addr((976+tile)*32),art+(24+tile)*32,31*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    if (++guard_load==16) boss->alive=1;
    return;
  }
  if (!boss->alive) {
    shot->active=0;
    if (guard_clear<48) ++guard_clear;
    return;
  }

  /* $23 and $24 each wind up for 48 ticks, change pose for seven,
   * then release pattern 11 or 10 during the final 32-tick hold. */
  if (shot->active) {
    shot->x+=shot->vx;
    if (shot->x < -256) shot->active=0;
  }
  u16 t=guard_tick;
  guard_minions(stage_player.x-zone_base);
  if (t>=362) {
    u16 age=t-362;
    if (!age) { summon_timer=8; summon_pose=1; }
    if (age<=300) {
      guard_pose=summon_pose;
      if (!--summon_timer) { summon_timer=9; summon_pose=3-summon_pose; }
      if (age<300 && (age&15)==12) guard_summon();
    } else guard_pose=0;
  } else if (t>=298) {
    guard_pose=9;
    if (t<330) guard_x-=2;
    else guard_x+=2;
    boss->x=guard_x-8;
  } else {
    u8 high=t>=149;
    if (high) t-=149;
    guard_pose=t<2 || t>=89?0:t<50?(high?5:3):t<57?(high?6:0):(high?7:4);
    if (t==65) {
      guard_shot=high?10:14;
      shot->active=1;
      shot->vx=-16;
      shot->x=(guard_x-24)*16;
      shot->y=(high?128:176)*16;
    }
  }
  if (++guard_tick==753) guard_tick=0;
}

static u8 guard_draw(u8 last)
{
  StageEnemy *boss=&stage_enemies[1];
  if (guard_load<16) return last;
  if ((boss->alive && !(boss->hit_flash&1)) ||
      (!boss->alive && guard_clear<32 && !(guard_clear&2)))
    last=ice_frame(last,guard_pose,guard_x,boss->y+16);
  if (boss->alive) for (u8 i=0;i<6;++i) {
    u8 age=rising[i].age;
    if (!age) continue;
    u8 pose=age<32?20+(((age-1)>>1)&1):18+(((age-32)>>1)&1);
    last=ice_frame(last,pose,rising[i].x,rise_y(age));
  }
  if (column_shots[0].active)
    last=ice_frame(last,guard_shot+((guard_tick>>1)&3),column_shots[0].x/16,column_shots[0].y/16);
  for (u8 i=0,x=136;i<boss->hp;i+=12,x+=8) {
    bios_sprlist[last].next=last+1;
    ++last;
    bios_sprlist[last].pos_x=x;
    bios_sprlist[last].pos_y=136;
    bios_sprlist[last].width=0;
    bios_sprlist[last].height=0;
    bios_sprlist[last].tile=PLAYER_TILE+48;
  }
  bios_sprlist[last].next=0;
  return last;
}
