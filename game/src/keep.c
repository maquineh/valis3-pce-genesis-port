/* STG2C. Stream the shaft, crystal garden and ascent to the roof. */
#include "shared.h"
#include "stage_physics.h"
#include "stage_combat.h"
#define KEEP_WORLD
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include <system.h>
#include <types.h>
#include "phase2_actor.h"
#include "story_font.h"

extern u8 next_module;
extern const u16 keep_room[],keep_cham[],keep_valna[];
extern u8 keep_actors[];
enum { HERO=352, KNIGHT=640, BAT=832, PLATFORM=864, CRYSTAL=896, CELL=1024, FONT=1100 };
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[2];
static const u16 *front,*rear;
static const u8 *grid;
static u16 camera_x,camera_y,last_row,defeated,lift;
static u8 room,cham,hold,zone,tick,pose,script,events;
static u16 timer;
static const u8 base_scene[]={FILE_STAGE2C_MMD,FILE_STAGE2C_GREEN_MMD,FILE_STAGE2C_B_MMD};

static void row(u16 y)
{
  u16 cols=room==2?32:64;
  u16 offset=(y&63)*128;
  const u16 *p=front+(y<<(room==2?5:6));
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+offset)|VRAM_W;
  for (u16 x=0;x<cols;++x) vdp_data_16=*p++;
  if (room) {
    p=rear+(y<<(room==2?5:6));
    vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB+offset)|VRAM_W;
    for (u16 x=0;x<cols;++x) vdp_data_16=*p++;
  }
}

static void scroll(void)
{
  camera_x=stage_player.x>120?stage_player.x-120:0;
  if (camera_x>keep_room[0]-256) camera_x=keep_room[0]-256;
  camera_y=stage_player.y>132?stage_player.y-132:0;
  if (camera_y>keep_room[1]-224) camera_y=keep_room[1]-224;
  if (room==1) camera_y=32;
  u16 top=camera_y>>3;
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  if (last_row!=top) {
    if (top+1==last_row) row(top);
    else if (top==last_row+1 && top+28<keep_room[1]/8) row(top+28);
    else for (u16 y=top;y<=top+28 && y<keep_room[1]/8;++y) row(y);
    last_row=top;
  }
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL)|VRAM_W;
  vdp_data_16=-camera_x;
  vdp_data_16=-(camera_x>>1);
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y&511;
  vdp_data_16=(room==2?136+((camera_y*3)>>2):camera_y)&511;
}

static u16 garden(u16 x)
{
  return x<128 || x>=256?208:x<192?192:176;
}

static u16 support(u16 x,u16 low,u16 high)
{
  for (u16 y=low>>3;y<=high>>3 && y<320;++y) {
    u8 v=grid[(y<<6)+(x>>3)];
    if (v) {
      u16 h=8*y+v-1;
      if (low<=h && h<=high) return h;
    }
  }
  return 0;
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  s16 x=p->x, feet=p->y+16;
  u8 pad=bios_joy1_hold;
  stage_combat_face(&stage_combat,pad&PAD_LEFT,pad&PAD_RIGHT);
  if ((pad&PAD_DOWN) && (bios_joy1_hit&PAD_B)) stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    x+=p->slide_dir?3:-3;
    --p->slide_timer;
  } else {
    if (pad&PAD_LEFT) x-=2;
    if (pad&PAD_RIGHT) x+=2;
    if (p->grounded && (bios_joy1_hit&PAD_B)) hold=19;
  }
  if (!room) x=x<32?32:x>464?464:x;
  else if (room==1) x=x<0?0:x>496?496:x;
  else x=x<72?72:x>152?152:x;
  if (hold && (pad&PAD_B)) { --hold; p->vy=-20; }
  else hold=0;
  if (p->vy<24) p->vy+=2;
  s16 dy=p->vy/4;
  u16 h=0;
  if (room==2 && lift>128) --lift;
  if (dy>=0) {
    if (!room) h=support(x+8,feet-(p->grounded?5:0),feet+(p->grounded?5:dy));
    else {
      u16 target=room==1?garden(x+8):lift;
      if (p->grounded || feet+dy>=target) h=target;
    }
  }
  if (h) { feet=h; p->grounded=1; p->vy=0; }
  else { feet+=dy; p->grounded=0; }
  if (feet<48) { feet=48; p->vy=hold=0; }
  if (feet>2528) { stage_combat.hp=0; stage_combat_set_dead(&stage_combat,1); }
  p->x=x;
  p->y=feet-16;
}

static void message(u8 number)
{
  static const char *const text[][3]={
    {"PRISONER","THE FIRE DEMON KOLILANBA","IS ON THE ROOF OF THE TOWER."},
    {"PRISONER","HE SEALED PRINCESS VALNA IN","CRYSTAL TO GIVE TO GLAMES."},
    {"PRISONER","VALNA IS IN THE ANNEX.","THE CRYSTAL CAUSES AGONY."},
    {"YUKO","VALNA! ARE YOU ALL RIGHT?","ARE YOU HURT?"},
    {"CHAM","YOU MUST BE VALNA. I'M CHAM.","YUKO AND I CAME TO SAVE YOU."},
    {"VALNA","THANK YOU FOR SAVING ME.","WHERE IS THE FIRE DEMON?"},
    {"VALNA","I WILL FACE HIM ON THE ROOF.","GO BACK FOR YOUR FRIEND."}
  };
  script=number;
#ifdef VALIS3_PAL
  timer=150;
#else
  timer=180;
#endif
  u8 index=number-1;
  vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_WINDOW)|VRAM_W;
  for (u8 y=0;y<7;++y) {
    const char *line=y&1?text[index][y>>1]:"";
    for (u8 x=0;x<32;++x) {
      u8 c=x>=2 && *line?*line++:' ';
      vdp_data_16=0xe000|(FONT+c-' ');
    }
  }
  vdp_ctrl_16=VDP_REG_WIN_VPOS|7;
}

static void advance(void)
{
  if (--timer && !(bios_joy1_hit&PAD_START)) return;
  if (script==1 || script==6) message(script+1);
  else if (script==4 || script==5) message(6);
  else {
    vdp_ctrl_16=VDP_REG_WIN_VPOS;
    script=0;
  }
}

static void spawn(u8 z)
{
  static const u16 places[][2]={{316,208},{316,448},{252,576},{96,800},
    {206,1088+55},{316,1376},{244,1568},{180,1824},{392,2112},{280,2360}};
  zone=z; tick=pose=0;
  u16 x=room?192:places[z][0],y=room?stage_player.y-30:places[z][1]-16;
  enemies[0]=(StageEnemy){x,y,32,464,3,!(defeated&(1u<<zone)),0,0};
  enemies[1].alive=0;
}

static u8 region(void)
{
  return room==1?0:(stage_player.y+16)>>8;
}

static void reset(void)
{
  u16 x=room==0?248:room==1?24:104;
  u16 y=room==0?2480:room==1?192:672;
  stage_player=(StagePhysics){x,y,0,1,0,0,0};
  stage_combat_init(&stage_combat,enemies,0,0,0,0,0,0,0,0);
  stage_combat.hp=campaign_items.hp;
  stage_combat.invulnerable=60;
  lift=688;
  hold=0;
  last_row=999;
  spawn(region());
}

static void load(void)
{
  room=keep_room[2];
  cham=next_module==FILE_KEEP_CHAM_MMD || next_module==FILE_GROVE_CHAM_MMD;
  front=keep_room+68+352*16;
  grid=(const u8 *)(front+320*64);
  rear=front+(room==1?2048:3072);
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(keep_room+68),352*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  u8 *actor=cham?(u8 *)(keep_cham+16):room==2?(u8 *)(keep_valna+16):keep_actors;
  bios_dma_xfer_word_ram(to_vdp_addr(HERO*32),actor,(cham?240:288)*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(KNIGHT*32),keep_actors+288*32,288*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(CELL*32),keep_actors+576*32,64*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  for (u8 i=0;i<sizeof(caption_font)/8;++i) {
    vdp_ctrl_32=to_vdp_addr((FONT+i)*32)|VRAM_W;
    for (u8 y=0;y<8;++y) {
      u32 v=0;
      for (u8 x=0;x<8;++x) v=(v<<4)|((caption_font[i][y]&(64>>x))?15:14);
      vdp_data_32=v;
    }
  }
  if (room==2) {
    /* Use the masonry colors for a continuous rim on the moving lift. */
    vdp_ctrl_32=to_vdp_addr(PLATFORM*32)|VRAM_W;
    for (u8 x=0;x<4;++x)
      for (u8 y=0;y<16;++y)
        vdp_data_32=y==0?0xffffffff:y==1 || y==12?0xeeeeeeee:
                    y==2 || y>=13?0x11111111:x&1?0x66666551:0x56666666;
  }
  if (!room) bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB)|VRAM_W,63,63,0);
  defeated=events=script=0;
  reset();
  u16 x,y;
  if (engine_resume_position(next_module,&x,&y)) {
    if (!room && x>=32 && x<=464 && y<=2480 && support(x+8,y+16,y+16)) {
      stage_player.x=x; stage_player.y=y;
      events=y<=928?3:y<=1840?1:0;
    } else if (room==1 && x<=496) {
      stage_player.x=x; stage_player.y=garden(x+8)-16;
    } else if (room==2 && y>=112 && y<=672) {
      stage_player.x=x; stage_player.y=y; lift=y+16;
    }
    spawn(region());
  }
  stage_items_begin(base_scene[room],&stage_combat.hp);
  corridor_shift=0;
  for (u8 i=0;i<3;++i) {
    static const u16 recover[][2]={{412,1984},{418,1344},{220,640}};
    u16 px=room==2?112:room?96+i*128:recover[i][0];
    u16 py=room==2?560-i*180:room?garden(px):recover[i][1];
    /* Separate byte stores avoid an odd word access on the 68000. */
    volatile StagePickup *item=&corridor_pickups[i];
    item->x=px;
    item->y=py-12;
    item->kind=room==1 && i==1?ITEM_POWER:ITEM_RECOVER;
    item->room=0;
    item->boxed=0;
  }
  stage_items_upload();
  if (room==1) {
    bios_dma_xfer_word_ram(to_vdp_addr(1170*32),(u8 *)(keep_valna+16),48*16);
    asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  }
}

static u8 walk_tick;
static void input(void)
{
  if (script) { advance(); return; }
  if (stage_combat.game_over) {
    if (stage_combat.death_timer) { --stage_combat.death_timer; return; }
    if (campaign_lose_life()) reset();
    return;
  }
  u16 prev=stage_player.x;
  move();
  if (stage_combat.game_over) return;
  if (prev==stage_player.x) walk_tick=0;
  else if (++walk_tick>48) walk_tick=1;
  if (region()!=zone) spawn(region());
  StageEnemy *e=enemies;
  ++tick;
  if (e->alive) {
    s16 dx=stage_player.x-e->x,dy=stage_player.y-e->y;
    e->direction=dx>0;
    if (room || (zone&1)) {
      pose=(tick>>3)&1;
      if ((tick&63)<48) {
        if (dx) e->x+=dx>0?1:-1;
        if (dy) e->y+=dy>0?1:-1;
      } else if (e->y>32) e->y-=2;
    } else if (dx>32 || dx<-32) {
      pose=(tick>>4)%3;
      u16 nx=e->x+(dx>0?1:-1);
      u16 h=support(nx+8,e->y+11,e->y+21);
      if (h && (tick&1)) { e->x=nx; e->y=h-16; }
    } else pose=(tick&31)<20?3:4;
  }
  u8 attack=(bios_joy1_hit&(PAD_A|PAD_C))!=0;
  u8 old=stage_combat.hp;
  u8 hit;
  if (cham && !stage_spell_input()) {
    /* A constant tail can become a longword at an odd stack address on 68000. */
    volatile StageAttackStyle whip;
    whip.damage=campaign_items.power;
    whip.cooldown=16; whip.reach=62; whip.contact_damage=3;
    whip.sweep=0; whip.freeze=0;
    hit=stage_combat_step_tuned(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                                32,144,0,0,whip);
  } else hit=stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                                32,144,0,stage_player.slide_timer!=0);
  if (stage_player.slide_timer)
    stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                             &stage_player.slide_hit,campaign_items.power);
  if (!enemies[0].alive) defeated|=1u<<zone;
  if (attack && stage_combat.attack_flash==7)
    engine_audio_command(CMD_PLAY_SFX,cham?CITY_SFX_WHIP:CITY_SFX_SWORD);
  if (hit || stage_combat.hp<old)
    engine_audio_command(CMD_PLAY_SFX,stage_combat.hp<old?CITY_SFX_HURT:CITY_SFX_HIT);
  if (!stage_player.grounded || stage_combat.game_over) return;
  if (!room && stage_player.y<=1840 && !(events&1)) { events|=1; message(1); }
  else if (!room && stage_player.y<=928 && !(events&2)) { events|=2; message(3); }
  else if (room==1 && stage_player.x>=300 && !events) { events=1; message(cham?5:4); }
}

static void piece(u8 slot,u16 tile,s16 x,s16 y,u8 w,u8 h,u8 flip)
{
  if (x>=256 || x<=-32 || y>=224 || y<=-32) return;
  bios_sprlist[slot].pos_x=128+x;
  bios_sprlist[slot].pos_y=128+y;
  bios_sprlist[slot].width=w-1;
  bios_sprlist[slot].height=h-1;
  bios_sprlist[slot].tile=tile;
  bios_sprlist[slot].priority=1;
  bios_sprlist[slot].palette=2;
  bios_sprlist[slot].h_flip=flip;
  bios_sprlist[slot].v_flip=0;
}

static void draw(void)
{
  for (u8 slot=0;slot<22;++slot) {
    bios_sprlist[slot].pos_x=bios_sprlist[slot].pos_y=0;
    bios_sprlist[slot].next=slot==21?0:slot+1;
  }
  u8 flip=!stage_combat.facing;
  u8 visible=!stage_combat.game_over && !(stage_combat.invulnerable&4);
  s16 x=stage_player.x-camera_x+8,y=stage_player.y-32-camera_y;
  if (cham) {
    u8 f=stage_combat.attack_flash?5:!stage_player.grounded?(stage_player.vy<0?3:4):
         walk_tick?1+((walk_tick>>3)&1):0;
    draw_actor(0,HERO+36*f,x-(f==5?(flip?32:16):24),y,48,48,3,flip,visible,21);
    if (f==5 && visible) {
      for (u8 i=0;i<2;++i) {
        piece(4+i,HERO+216+16*i,x+(flip?-64:32),y+32*i,4,i?2:4,flip);
        bios_sprlist[4+i].palette=3;
      }
    }
  } else {
    u8 f=stage_combat.attack_flash || stage_player.slide_timer?3:
         !stage_player.grounded?(stage_player.vy<0?4:5):walk_tick?1+((walk_tick>>3)&1):0;
    draw_actor(0,HERO+48*f,x-(room==2?(flip?40:24):flip?48:16),y+(stage_player.slide_timer?8:0),64,48,3,flip,visible,21);
  }
  StageEnemy *e=enemies;
  s16 ex=e->x+8-camera_x;

  s16 ey=e->y-camera_y;
  if (e->alive && !(e->hit_flash&1) && ex>=-24 && ex<280 && ey>=-16 && ey<272) {
    if (room || (zone&1)) piece(6,BAT+16*pose,ex-16,ey-16,4,4,!e->direction);
    else draw_actor(6,KNIGHT+36*pose,ex-24,ey-(pose==4?48:32),48,pose==4?64:48,2,!e->direction,1,21);
  }
  if (!room && script) draw_actor(10,CELL,x>128?32:160,96,64,64,2,0,1,21);
  if (room==1 && (!events || script==4 || script==5)) {
    for (u8 i=0;i<2;++i) piece(10+i,CRYSTAL+16*i,376-camera_x,112+32*i,4,4,0);
  } else if (room==1 && camera_x>100)
    draw_actor(10,1170,352-camera_x,128,64,48,3,1,1,21);
  if (room==2)
    for (u8 i=0;i<3;++i) piece(10+i,PLATFORM,72+32*i,lift-camera_y,4,2,0);
  u8 last=21;
  if (!script) {
    for (u8 i=0;i<3;++i)
      if (stage_combat.hp>8*i) last=stage_items_sprite(last,224+i*8,8,ITEM_HEAL,256);
    stage_items_draw(last,0,camera_x,-camera_y,256);
  }
  bios_copy_sprlist();
}

static void leave(void)
{
  bios_vdp_disp_disable();
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=0;
  vdp_data_16=0;
}

void main(void)
{
  static const vdp_reg regs[]={VDP_REG_PL_SIZE|VDP_PL_W64|0x10,
    VDP_REG_WIN_ADDR|(BIOS_VDP_DEFAULT_WINDOW>>10),VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,
    VDP_REG_MODE4,VDP_REG_MODE3,0};
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  load();
  scroll();
  draw();
  bios_load_pal_update((Palette *)(keep_room+3));
  bios_vblank_wait_default();
  vdp_ctrl_16=VDP_REG_AUTOINC|2;
  vdp_ctrl_32=CRAM_W;
  for (u8 i=0;i<64;++i)
    vdp_data_16=i<48?keep_room[4+i]:cham?keep_cham[i-48]:room==2?keep_valna[i-48]:keep_room[4+i];
  while ((vdp_hvcounter_v&0xf8)!=0xe0) {}
  bios_vdp_disp_enable();
  for (;;) {
    bios_vblank_wait_default();
    u8 busy=script;
    input();
    if (stage_items_game_over()) { leave(); return; }
    if (!busy)
      stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                       !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    scroll();
    draw();
    if (busy || script || !stage_player.grounded || stage_combat.game_over) continue;
    if (room==2?lift==128:room?stage_player.x>=480:stage_player.y<=128 && stage_player.x<88) {
      u8 target=room==2?FILE_STAGE2_BOSS_MMD:room?FILE_STAGE2C_B_MMD:
                cham?FILE_GROVE_CHAM_MMD:FILE_STAGE2C_GREEN_MMD;
      leave();
      engine_transition_scene(target,target,room==2?48:room?104:24,room==2?160:room?672:192,&next_module);
      return;
    }
    if (bios_joy1_hit&PAD_START) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      leave();
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
