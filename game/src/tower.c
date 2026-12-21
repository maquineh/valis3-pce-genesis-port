#define TOWER_ASYNC_JUMP
#include "shared.h"
#define STAGE_WIDE_SLIDE
#include "stage_physics.h"
#define STAGE_ENEMY_MAX 13
static unsigned char combat_count;
#define STAGE_COMBAT_COUNT combat_count
#define GALLERY_ROOM
#include "stage_combat.h"
#define TOWER_ROOM
#include "stage_pickups.h"
#include "scene_save.h"
#include "resource.h"
#include "engine.h"
#include "phase2_video.h"
#include "phase2_motion.h"
#include <main/io.def.h>
#include <main/memmap.h>
#include <system.h>
#include "phase2_actor.h"

extern u8 next_module, tower_actors[];
extern const u16 tower1_data[], tower2_data[];
static const u16 *tower_data;
#define REAR (tower_data+65+176*16)
#define FRONT (REAR+2048)
#define FLOORS (FRONT+10240)
#define TRAPS (FLOORS+160)
StagePhysics stage_player;
static StageCombat stage_combat;
static StageEnemy enemies[STAGE_ENEMY_MAX];
static u16 camera_y, tick, last_row;
static u8 walk;
#define KNIGHT_TILE 640
#define KNIGHT_COUNT 3
#define knight_camera_x 0
#define knight_camera_y ((s16)camera_y)
static u8 knight_floor(s16 x,s16 y)
{
  return x>=0 && x<256 && (FLOORS[y>>4]&(1u<<(x>>4)));
}
static u8 fly_wait[5];
#include "stg5_knights.h"
#define BAR_TILE 932
#define BAR_COUNT 8
#include "stg5_bars.h"
#include "tower_shooters.h"

/* $9A80 selects animation 44 before dispatching $8849. Horizontal
 * and vertical positions use sixteenths of a pixel in left and right. */
static const u16 *flyers;
static u8 fly_tick[5],fly_pose[5];
enum { FLY_TILE=1144 };

static void reset_flyers(void)
{
  for (u8 i=0;i<5;++i) {
    StageEnemy *e=enemies+8+i;
    e->alive=0;
    if (i>=flyers[0]) continue;
    s16 x=flyers[1+2*i],y=flyers[2+2*i];
    *e=(StageEnemy){x-8,y-16,x*16,y*16,8,0,0,0};
    fly_tick[i]=fly_wait[i]=fly_pose[i]=0;
  }
}

static void fly_step(void)
{
  static const s8 wave[]={0,3,5,7,8,7,5,3,0,-3,-5,-7,-8,-7,-5,-3};
  for (u8 i=0;i<flyers[0];++i) {
    StageEnemy *e=enemies+8+i;
    if (!e->hp || e->hit_flash) continue;
    s16 y=e->y+16-camera_y;
    if (!e->alive && fly_wait[i]==255) {
      if (y< -48 || y>=288) fly_wait[i]=0;
      continue;
    }
    if (y< -48 || y>=288) {
      if (e->alive) {
        s16 x=flyers[1+2*i],feet=flyers[2+2*i];
        *e=(StageEnemy){x-8,feet-16,x*16,feet*16,e->hp,0,0,0};
        fly_wait[i]=255;
      }
      continue;
    }
    if (!e->alive) {
      s16 dx=stage_player.x-e->x;
      if (dx< -80 || dx>=80) continue;
      e->alive=1;
      fly_tick[i]=fly_pose[i]=0;
      fly_wait[i]=30;
      stage_player.slide_hit&=~(1u<<(8+i));
    }
    if (!fly_tick[i]) {
      u8 a=tower_angle((stage_player.x+8)*16-e->left,(stage_player.y+16)*16-e->right);
      if (!(a&7)) ++a;
      else if ((a&7)==7) --a;
      e->direction=((a+1)>>1)&15;
    }
    if (!fly_wait[i] || fly_wait[i]==30) {
      e->left+=wave[e->direction];
      e->right+=wave[(e->direction+12)&15];
      e->x=(e->left>>4)-8;
      e->y=(e->right>>4)-16;
    }
    if (fly_wait[i]) --fly_wait[i];
    if (++fly_tick[i]==30) fly_tick[i]=0;
    if (++fly_pose[i]==13) fly_pose[i]=1;
  }
}

static u8 draw_flyers(u8 last)
{
  for (u8 i=0;i<flyers[0];++i) {
    StageEnemy *e=enemies+8+i;
    s16 y=e->y+16-camera_y;
    if (!e->alive || y<0 || y>=260 || (e->hit_flash&1)) continue;
    bios_sprlist[last].next=last+1;
    draw_actor(last+1,FLY_TILE+(fly_pose[i]>6?25:0),e->x-12,y-36,
               40,40,2,e->direction>8,1,last+4);
    last+=4;
  }
  return last;
}

static const u16 *walls;
static u8 crawl_age[3];
enum { CRAWL_TILE=608 };

static u8 solid(s16 x,s16 y)
{
  return x>=0 && x<16 && y>=0 && y<160 && (walls[y]&(1u<<x));
}

/* $9890 probes ahead and along the left side, then $5529 moves
 * half a pixel. left/right store the two half-pixel coordinates. */
static void crawlers(void)
{
  static const s8 dx[]={0,1,0,-1},dy[]={-1,0,1,0};
  for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+KNIGHT_COUNT+i;
    if (!e->alive || e->hit_flash) continue;
    s16 x=e->left>>5,y=e->right>>5;
    u8 dir=e->direction;
    if (solid(x+dx[dir],y+dy[dir])) dir=(dir+1)&3;
    else if (!solid(x+dy[dir],y-dx[dir])) dir=(dir+3)&3;
    crawl_age[i]=dir==e->direction?(crawl_age[i]+1)&15:0;
    e->direction=dir;
    e->left+=dx[dir];
    e->right+=dy[dir];
    e->x=(e->left>>1)-8;
    e->y=(e->right>>1)-16;
  }
}

static u8 draw_crawlers(u8 last)
{
  for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+KNIGHT_COUNT+i;
    s16 y=e->y-camera_y;
    if (!e->alive || y<=-16 || y>=224 || (e->hit_flash&1)) continue;
    bios_sprlist[last].next=last+1;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[++last];
    sat[0]=128+y;
    sat[1]=0x0500;
    sat[2]=0xc000|(CRAWL_TILE+8*e->direction+4*(crawl_age[i]>>3));
    sat[3]=128+e->x;
  }
  return last;
}

static void nearby(void)
{
  /* Keep health and movement phase across camera changes. Only nearby
   * enemies can be hit, including by wide spells. */
  for (u8 i=0;i<6;++i) {
    StageEnemy *e=enemies+i;
    s16 y=e->y-camera_y;
    e->alive=e->hp && y>=-32 && y<=(i<KNIGHT_COUNT?272:240);
  }
}

static void stream(void)
{
  /* Keep a 64-row ring around the camera. The back plane wraps independently. */
  u16 row=camera_y>>3;
  if (row!=last_row) {
    u16 begin=row, end=row+29;
    if (last_row+1==row) begin=end-1;
    else if (row+1==last_row) end=begin+1;
    if (end>320) end=320;
    for (u16 i=begin;i<end;++i) {
      vdp_ctrl_32=to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA+64*(i&63))|VRAM_W;
      for (u16 x=0;x<32;++x) vdp_data_16=FRONT[i*32+x];
    }
    last_row=row;
  }
  vdp_ctrl_32=VSRAM_W;
  vdp_data_16=camera_y&511;
  vdp_data_16=(camera_y>>1)&511;
}

static void reset(void)
{
  stage_player=(StagePhysics){32,2496,0,1};
  stage_combat_init(&stage_combat,enemies,0,0,0,240,0,0,0,240);
  stage_combat.hp=campaign_items.hp;
  camera_y=2336;
  last_row=999;
  const u16 *records=TRAPS+160;
  knight_seed=0x7a16;
  for (u8 i=0;i<KNIGHT_COUNT;++i) {
    if (i>=records[0]) { enemies[i].alive=enemies[i].hp=0; continue; }
    s16 x=records[1+2*i],feet=records[2+2*i];
    enemies[i]=(StageEnemy){x-8,feet-16,x*2,x,20,1,0,0};
    knight_frame[i]=41;
    knight_recovery[i]=0;
    knight_age[i]=knight_block[i]=0;
  }
  const u16 *bugs=walls+160;
  for (u8 i=0;i<3;++i) {
    StageEnemy *e=enemies+KNIGHT_COUNT+i;
    if (i>=bugs[0]) { e->alive=e->hp=0; continue; }
    s16 x=bugs[1+i*2],feet=bugs[2+i*2];
    *e=(StageEnemy){x-8,feet-16,2*x,2*feet,4,1,3,0};
    crawl_age[i]=0;
  }
  reset_shooters();
  reset_flyers();
  combat_count=6;
  walk=jump_extend=0;
}

static void move(void)
{
  StagePhysics *p=&stage_player;
  u16 keys=bios_joy1_hold;
  stage_combat_face(&stage_combat,keys&PAD_LEFT,keys&PAD_RIGHT);
  s16 x=p->x;
  u8 jump=p->grounded && (bios_joy1_hit&PAD_B);
  if (jump && (keys&PAD_DOWN)) stage_slide_start(p,stage_combat.facing);
  if (p->slide_timer) {
    jump=0;
    --p->slide_timer;
    x+=p->slide_dir?3:-3;
  } else {
    x+=keys&PAD_LEFT?-2:keys&PAD_RIGHT?2:0;
    if (jump) {
      jump_extend=21;
      /* Let the sub CPU start the jump sound during the collision pass. */
      engine_jump_poll(1);
      *ga_reg_comcmd1=CITY_SFX_JUMP;
      *ga_reg_comcmd0=CMD_PLAY_SFX;
      jump_pending=1;
    }
  }
  if (x<0) x=0;
  if (x>240) x=240;
  if (jump_extend && (keys&PAD_B)) { p->vy=-20; --jump_extend; }
  else jump_extend=0;
  if (p->vy<24) p->vy+=2;
  s16 step=p->vy/4, feet=p->y+16, dest=feet+(step?step:1);
  u16 bit=1u<<((x+8)>>4);
  p->grounded=0;
  if (dest>=feet) {
    u16 row=(feet+15)>>4;
    if (row<160 && dest>=row*16) {
      if ((TRAPS[row]&bit) && !stage_combat.invulnerable) {
        stage_combat.hp=stage_combat.hp>8?stage_combat.hp-8:0;
        stage_combat.invulnerable=60;
        p->vy=-18;
        if (!stage_combat.hp) stage_combat_set_dead(&stage_combat,1);
      } else if (FLOORS[row]&bit) {
        dest=row*16; p->vy=0; p->grounded=1;
      }
    }
  }
  if (dest<64) { dest=64; jump_extend=0; p->vy=0; }
  if (dest>2512) dest=2512;
  if (x==p->x || !p->grounded) walk=0;
  else if (++walk>48) walk=1;
  p->x=x; p->y=dest-16;
  if (dest<camera_y+110) camera_y=dest>110?dest-110:0;
  if (dest>camera_y+176) camera_y=dest-176;
}

static void draw(void)
{
  stream();
  u8 frame=phase2_pose(&stage_player,stage_combat.attack_flash,walk);
  u8 flip=!stage_combat.facing;
  draw_actor(0,176+frame*48,stage_player.x-(flip?40:8),stage_player.y-camera_y-32,
             64,48,3,flip,!stage_combat.game_over && !(stage_combat.invulnerable&4),5);
  u8 last=draw_crawlers(draw_knights());
  if (!shooter_idle()) last=draw_shooters(last);
  if (camera_y<1952) last=draw_flyers(last);
  if (tower_data==tower1_data && camera_y<2144) last=draw_bars(last,0,camera_y);
  for (u8 i=0;i<stage_combat.hp;i+=8)
    last=stage_items_sprite(last,220+i,8,ITEM_HEAL,256);
  stage_items_draw(last,0,0,-camera_y,256);
  bios_copy_sprlist();
}

void main(void)
{
  static const vdp_reg regs[]={VDP_REG_PL_SIZE|VDP_PL_W32|0x10,
    VDP_REG_MODE4,VDP_REG_MODE3,VDP_REG_WIN_HPOS,VDP_REG_WIN_VPOS,0};
  tower_data=next_module==FILE_TOWER2_MMD?tower2_data:tower1_data;
  const u16 *sprites=tower1_data+30978/2+5;
  walls=tower_data==tower1_data?sprites+292*16:TRAPS+160+7;
  const u16 *bank=sprites+292*16+160+7+32*16;
  shooters=tower_data==tower1_data?bank:walls+160+5;
  const u16 *wing_bank=bank+7+168*16+16+6*16;
  flyers=tower_data==tower1_data?wing_bank:shooters+11;
  bios_load_vdp_regs_default();
  bios_load_vdp_regs(regs);
  bios_vdp_disp_disable();
  phase2_scroll(0);
  bios_dma_xfer_word_ram(to_vdp_addr(0),(u8 *)(tower_data+65),176*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(176*32),tower_actors,432*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(CRAWL_TILE*32),(u8 *)(sprites+292*16+160+7),32*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(SHOOTER_TILE*32),(u8 *)(bank+7),168*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(KNIGHT_TILE*32),(u8 *)sprites,292*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  bios_dma_xfer_word_ram(to_vdp_addr(FLY_TILE*32),(u8 *)(wing_bank+11),50*16);
  asm volatile("" ::: "d0","d1","d2","a0","a1","memory");
  load_bars(bank+7+168*16);
  bios_dma_xfer_word_ram(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB),(u8 *)REAR,2048);
  jump_pending=0;
  reset();
  tick=0;
  if (engine_resume_position(next_module,&stage_player.x,&stage_player.y)) {
    camera_y=stage_player.y>144?stage_player.y-144:0;
    if (camera_y>2336) camera_y=2336;
    stage_player.grounded=0;
  }
  stage_items_begin(next_module,&stage_combat.hp);
  stage_items_upload();
  nearby();
  knights();
  draw();
  phase2_reveal((Palette *)tower_data);
  for (;;) {
    bios_vblank_wait_default();
    engine_jump_poll(0);
    ++tick;
    if (stage_combat.game_over) {
      if (stage_combat.death_timer) --stage_combat.death_timer;
      else {
        stage_items_lose_life();
        if (stage_items_game_over()) return;
        reset();
        nearby();
        knights();
      }
      draw();
      continue;
    }
    /* move consumes the final slide tick before the hazard pass. */
    u8 sliding=stage_player.slide_timer;
    move();
    nearby();
    knights();
    crawlers();
    if (!shooter_idle()) shooters_step();
    if (camera_y<1952 || combat_count>8) fly_step();
    combat_count=camera_y<1952?8+flyers[0]:shooter_idle()?KNIGHT_COUNT:8;
    u8 attack=(bios_joy1_hit&(PAD_A|PAD_C)) && !stage_player.slide_timer;
    stage_items_attack(&stage_combat,enemies,attack,stage_player.x,stage_player.y,
                       32,2496,0,stage_player.slide_timer!=0);
    if (stage_player.slide_timer)
      stage_combat_slide_power(&stage_combat,enemies,stage_player.x,stage_player.y,
                               &stage_player.slide_hit,campaign_items.power);
    if (tower_data==tower1_data && camera_y<2144) bar_contact(sliding || stage_player.slide_timer);
    stage_items_tick(0,stage_player.x+8,stage_player.y+16,&stage_combat.hp,
                     !stage_combat.game_over,stage_combat.facing,stage_combat.attack_flash);
    draw();
    if (stage_player.grounded && stage_player.y==96 && !stage_combat.game_over) {
      u8 target=next_module==FILE_TOWER2_MMD?FILE_PLANETS_MMD:FILE_STAGE5A_MMD;
      engine_transition_scene(target,target,32,target==FILE_PLANETS_MMD?144:112,&next_module);
      return;
    }
    if ((bios_joy1_hit&PAD_START) && !stage_combat.game_over && stage_player.grounded) {
      engine_save_position(next_module,stage_player.x,stage_player.y);
      next_module=FILE_GAME_MMD;
      return;
    }
  }
}
