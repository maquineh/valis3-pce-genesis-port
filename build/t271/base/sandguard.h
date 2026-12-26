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

#ifdef STG4B_GUARDIAN_ROOM
/* The BIOS presents the SAT built by guard_draw on the next VBlank.
 * PCE poses keep the desert colors. Only poses 75/76/77/79/80 have
 * registered MD counterparts. Damage takes precedence for six frames. */
enum { GUARD_RED_FRAMES=6, GUARD_BASE_TILE=408 };


__attribute__((noinline,cold))
static void guard_colors(void)
{
  const u16 *pair=phase4_room+68+396*16;
  if (guard_palette.bank==2) pair+=32;
  boss_set_colors(0,guard_palette.bank?pair:phase4_room+68+406*16);
  boss_set_colors(64,guard_palette.bank?pair+16:phase4_room+36);
  guard_palette.pending=0;
}

/* Keep the bases on the sand line. In either MD bank the ring and
 * flying minions share the body's inks, leaving sky slots for the
 * emerging minions. See pack_phase4.guard_palettes. */
static u8 guard_attack(u8 last,u8 pose,s16 x,s16 y)
{
  u8 end=ice_frame(last,pose,x,y);
  while (last<end) {
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
    u16 t=sat[2]&2047;
    if (t==1464 || t==464) sat[2]=0xa000|GUARD_BASE_TILE;
    else if (t==1468 || t==456) sat[2]=0xa000|(GUARD_BASE_TILE+4);
    else if (t==460 || t==468) sat[2]=0x8000|t;
    else if (guard_palette.bank) sat[2]=0xc000|t;
  }
  return end;
}
#else
#define guard_attack ice_frame
#endif

/* Once the camera has locked, move the last three sky rows to line 1
 * and use their three freed entries for the ring. The 32 columns of
 * plane B begin at (1280 / 16) % 64 = 16. See pack_phase4.guard_sky. */
static void guard_sky(void)
{
  const u16 *p=phase4_room+68+400*16;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u16 row=9;row<12;++row) {
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB+row*128+16*2)|VRAM_W;
    for (u8 x=0;x<32;++x) vdp_data_16=*p++;
  }
  boss_set_colors(0,p);
  boss_set_colors(32,p+16);
}

#ifndef STG4B_GUARDIAN_ROOM
static void guard_restore_sky(void)
{
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u16 row=9;row<12;++row) {
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB+row*128+16*2)|VRAM_W;
    for (u8 x=0;x<32;++x) vdp_data_16=rear[(80+x)*28+row];
  }
  boss_set_colors(0,phase4_room+4);
  boss_set_colors(32,phase4_room+20);
}
#else
/* Leave the locked sky and all attack inks intact through the last
 * frozen SAT. Only after the link is cut can the sky reclaim line 0.
 * The old band at y72..95 still uses line 1 until the scroll switches. */
__attribute__((noinline,cold))
static void guard_restore_sky(void)
{
  vdp_ctrl_32=to_vdp_addr(0)|CRAM_W;
  const u32 *p=(const u32 *)(phase4_room+4);
  asm volatile(".rept 8\n\tmove.l (%0)+,(%1)\n\t.endr"
               : "+a"(p) : "a"(0xc00000) : "memory");
  guard_palette.bank=guard_palette.pending=0;
}

/* After HScroll the old band is no longer visible. The new sand needs
 * 8..A and the desert actors need line 2 before the next SAT. */
__attribute__((noinline,cold))
static void guard_restore_actors(void)
{
  if (guard_load!=16) return;
  vdp_ctrl_32=to_vdp_addr(48)|CRAM_W;
  const u32 *p=(const u32 *)(phase4_room+28);
  asm volatile(".rept 12\n\tmove.l (%0)+,(%1)\n\t.endr"
               : "+a"(p) : "a"(0xc00000) : "memory");
  /* The refill replaced B16..32. Retire the remaining locked band
   * offscreen after both scroll words have taken effect. */
  for (u16 row=9;row<12;++row) {
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB+row*128+33*2)|VRAM_W;
    for (u8 x=33;x<48;++x) vdp_data_16=rear[(64+x)*28+row];
  }
}
#endif

static void guard_summon(void)
{
  /* $7A06 followed by the high byte of a multiply by 13. */
  u8 random=stage_random(&guard_seed);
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
    } else if (guard_load==1) guard_sky();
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
#ifdef STG4B_GUARDIAN_ROOM
  if (guard_clear>32) return last;
  u8 bank=guard_clear<32 && ((0x37u>>guard_pose)&1);
  if (boss_color_ticks) {
    --boss_color_ticks;
    if (boss_color_ticks && boss_color_ticks<=GUARD_RED_FRAMES) bank=2;
  }
  if (bank!=guard_palette.bank) {
    guard_palette.bank=bank;
    guard_palette.pending=1;
  }
  u8 visible=boss->alive;
#else
  u8 visible=boss->alive && !(boss->hit_flash&1);
#endif
  if (visible || (!boss->alive && guard_clear<32 && !(guard_clear&2)))
    last=ice_frame(last,guard_pose,guard_x,boss->y+16);
  if (boss->alive) for (u8 i=0;i<6;++i) {
    u8 age=rising[i].age;
    if (!age) continue;
    u8 pose=age<32?20+(((age-1)>>1)&1):18+(((age-32)>>1)&1);
    last=guard_attack(last,pose,rising[i].x,rise_y(age));
  }
  if (column_shots[0].active)
    last=guard_attack(last,guard_shot+((guard_tick>>1)&3),column_shots[0].x/16,column_shots[0].y/16);
  for (u8 i=0,x=136;i<boss->hp;i+=12,x+=8) {
    bios_sprlist[last].next=last+1;
    ++last;
    bios_sprlist[last].pos_x=x;
    bios_sprlist[last].pos_y=136;
    bios_sprlist[last].width=0;
    bios_sprlist[last].height=0;
    bios_sprlist[last].palette=3;
    bios_sprlist[last].tile=BOSS_HEART;
  }
  bios_sprlist[last].next=0;
  return last;
}
