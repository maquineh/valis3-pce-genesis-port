/* Native SAT poses packed by tools/pack_stg1a_party.py. The alternate
 * actors reuse the 160 walk tiles only while Yuko is off screen. */
enum { YUKO, CHAM, VALNA };
static u8 hero, hero_loaded, hero_pending, hero_swap, hero_portrait;
typedef struct { u16 x; s16 y; s8 dx,dy; u8 ticks,damage; } PartyShot;
static PartyShot bolts[6]; /* Two volleys, Q4 coordinates. */
static u8 volley,party_charged;

static const u8 *party_pose(u8 id)
{
  return (const u8 *)PARTY_RAM + (u16)id*80;
}

static void party_tiles(u8 id,u16 tile)
{
  const u8 *pose=party_pose(id);
  const u8 *p=pose+8;
  for (u8 i=0;i<pose[0];++i,p+=8) {
    u16 count=(p[4]*p[5])>>6;
    const u8 *src=(const u8 *)PARTY_RAM+((p[0]<<8)|p[1]);
    bios_dma_xfer(to_vdp_addr(tile*32),src,count*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    tile+=count;
  }
}

static void party_vblank(void)
{
  if (hero_portrait!=hero) {
    hero_portrait=hero;
    bios_dma_xfer(to_vdp_addr(1249*32),(const u8 *)PARTY_RAM+46720+128*hero,64);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
    for (u8 row=0;row<2;++row) {
      vdp_ctrl_32=to_vdp_addr(STAGE1A_WINDOW_ADDR+(row+2)*128+48)|VRAM_W;
      vdp_data_16=0x6000|(1249+row*2);
      vdp_data_16=0x6000|(1250+row*2);
    }
  }
  if (hero_loaded==hero_pending) return;
  if (hero_pending==255)
    stage1a_upload_word_ram_tiles(STAGE1A_ROOM3_WALK_TILE_BASE,res_roof_walk,
                                STAGE1A_ROOM1_WALK_TILE_COUNT);
  else {
    party_tiles(hero_pending,837);
    if (hero_pending>=32 && (hero_loaded>=64 || hero_loaded<32)) {
      party_tiles(52,981);
      party_tiles(53,989);
    }
  }
  hero_loaded=hero_pending;
}

static void party_draw(s16 x,s16 y,u8 flip,u8 *slot,u8 walk,u8 grounded,
                       s16 vy,u8 low,u8 attack,u8 dash,u8 hurt,u8 casting)
{
  u8 pose=0;
  if (casting) {
    static const u8 valna_phase[]={7,11,13,17,41,47,53};
    pose=24;
    if (hero==CHAM) pose+=casting>=11;
    else while (pose<31 && casting>=valna_phase[pose-24]) ++pose;
  }
  else if (hurt) pose=9;
  else if (dash) pose=dash>28?22:dash>24?23:10;
  else if (attack) {
    if (hero==CHAM) {
      u8 t=attack;
      if (low) pose=t<=5?15:t<=11?11:t<=13?12:t==14?26:27;
      else if (grounded) pose=t<=6?11:t<=11?12:t==12?13:14;
      else pose=t<=10?16:t<=13?17:t==14?18:19;
    } else if (!grounded) pose=attack<=2?16:17;
    else if (low) pose=attack<=2?6:15;
    else pose=attack<=2 || attack>=14?11:12;
  } else if (!grounded) pose=vy<0?7:8;
  else if (low) pose=6;
  else if (walk) {
    u8 t=(u16)(walk-1)%44;
    pose=t<8?1:t<16?2:t<22?3:t<30?4:t<38?5:3;
  }
  hero_pending=(hero-1)*32+pose;
  const u8 *record=party_pose(hero_pending);
  const u8 *p=record+8;
  u16 tile=837;
  for (u8 i=0;i<record[0];++i,p+=8) {
    s16 dx=(s8)p[2];
    if (flip) dx=-dx-p[4];
    stage1a_draw_sprite(tile,x+dx,y+(s8)p[3],p[4],p[5],p[6],flip,slot);
    tile+=(p[4]*p[5])>>6;
  }
}

static void party_bolt(const PartyShot *w,s16 camera,u8 *slot)
{
  if (!w->ticks) return;
  const u8 *p=party_pose(52+((w->ticks>>1)&1));
  u16 tile=(w->ticks&2)?989:981;
  for (u8 i=0;i<p[0];++i)
    stage1a_draw_sprite(tile+i*4,(w->x>>4)-camera-8,(w->y>>4)-8,16,16,p[14+i*8],w->dx<0,slot);
}

static void party_reset(void)
{
  volley=0;
  for (u8 i=0;i<6;i++) bolts[i].ticks=0;
}

static void party_attack(u8 tick,s16 x,s16 feet,u8 flip,u8 low,u8 grounded)
{
  s16 dir=flip?-1:1;
  if (hero==CHAM) {
    static const u8 damage[]={3,4,5,6,6,7};
    u8 release=low || !grounded?14:12;
    if (tick+1==release) engine_audio_command(CMD_PLAY_SFX,CITY_SFX_WHIP);
    if (tick==release && !stage1a_wave.ticks) {
      stage1a_wave.damage=damage[(campaign_items.power-1)*2+party_charged];
      stage1a_wave.ticks=13;
    }
    stage1a_wave.x=x+dir*44;
    stage1a_wave.y=feet-(low?17:grounded?27:33);
  } else if (hero==VALNA && tick==1) {
    PartyShot *w=bolts+volley;
    volley=3-volley;
    u8 powered=campaign_items.power>1;
    u8 life=powered && party_charged?40:26;
    u8 damage=powered && !party_charged?3:2;
    s16 y=(feet-(low?16:32))*16;
    w[0]=(PartyShot){(x+dir*16)*16,y+(party_charged?256:0),dir*40,0,life,damage};
    w[1]=(PartyShot){w->x,y,dir*40,0,party_charged?life:0,2};
    w[2]=(PartyShot){w->x,y,dir*15,-37,powered?life:0,party_charged?4:3};
  }
}

static u8 party_contact_q4(s16 x,s16 y,s16 rx,s16 ry,u8 consume)
{
  /* $C446 accepts floor(abs(delta)/16) <= summed radii. Strict
   * bounds below include one extra pixel: 2x22, 28x20 and 4x6. */
  if (hero==YUKO) for (u8 i=0;i<2;i++) {
    Stage1AWave *w=i?&previous_wave:&stage1a_wave;
    s16 dx=w->x*16-x,dy=w->y*16-y;
    if (w->ticks && dx>-(rx+3)*16 && dx<(rx+3)*16 && dy>-(ry+23)*16 && dy<(ry+23)*16) {
      if (consume) w->ticks=0;
      return w->damage;
    }
  }
  if (hero==CHAM && stage1a_wave.ticks) {
    s16 dx=stage1a_wave.x*16-x,dy=stage1a_wave.y*16-y;
    if (dx>-(rx+29)*16 && dx<(rx+29)*16 && dy>-(ry+21)*16 && dy<(ry+21)*16)
      return stage1a_wave.damage;
  }
  if (hero==VALNA) for (u8 i=0;i<6;i++) {
    PartyShot *w=bolts+i;
    if (!w->ticks) continue;
    s16 dx=w->x-x,dy=w->y-y;
    if (dx>-(rx+5)*16 && dx<(rx+5)*16 && dy>-(ry+7)*16 && dy<(ry+7)*16) {
      if (consume) w->ticks=0;
      return w->damage;
    }
  }
  return 0;
}

static u8 party_step(Stage1AFlyer *e)
{
  if (hero==CHAM && stage1a_wave.ticks) --stage1a_wave.ticks;
  if (hero==VALNA) for (u8 i=0;i<6;i++) {
    PartyShot *w=bolts+i;
    if (w->ticks && --w->ticks) { w->x+=w->dx; w->y+=w->dy; }
  }
  if (!e->active || !e->hp || e->hit_timer) return 0;
  u8 damage=party_contact_q4(e->x_q4,e->y_q4-12*16,12,10,1);
  if (!damage) return 0;
  stage1a_flyer_damage(e,damage);
  return STG1A_FLYER_HIT;
}
