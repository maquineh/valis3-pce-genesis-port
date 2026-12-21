/* STG2A $8567. The scorpion uses slot 1. Each plant has its own timer,
 * quarter-pixel position and patrol interval. */
enum { PLANTS=11, SEEDS=6 };
static const u16 plant_site[PLANTS][4]={
  /* center, local feet, directional stop points in quarter pixels.
   * $5AE0 checks the adjacent 16px cell before moving. A spawn may
   * start outside the interval and can only approach it from there. */
  {40,2336,191,320},{184,1908,191,832},{184,1824,639,832},
  {104,1440,447,576},{184,1152,703,832},{136,800,447,576},
  {88,544,383,384},{200,544,767,768},{200,448,767,768},
  {40,416,191,192},{104,368,383,384}
};
static u16 plant_age[PLANTS];
static u8 plant_pose[PLANTS];
typedef struct { s16 x,y,vx,vy; u8 age,frame; } Seed;
static Seed seeds[SEEDS];

static StageEnemy *plant_slot(u8 i)
{
  return stage_enemies+(i?i+1:0);
}

static void plants_reset(u8 enabled)
{
  for (u8 i=0;i<PLANTS;++i) {
    s16 x=plant_site[i][0];
    *plant_slot(i)=(StageEnemy){x-8,-64,x*4,1,enabled?2:0,0,x<128,0};
    plant_age[i]=plant_pose[i]=0;
  }
  for (u8 i=0;i<SEEDS;++i) seeds[i].age=0;
}

static void scatter(s16 x,s16 y)
{
  static const s8 vx[]={4,-4,6,-6};
  u8 k=0;
  for (u8 i=0;i<SEEDS && k<4;++i) {
    Seed *b=seeds+i;
    if (b->age) continue;
    *b=(Seed){x,(y-32)*2,vx[k],k<2?-16:-14,1,0};
    ++k;
  }
}

static void plants_step(void)
{
  for (u8 i=0;i<SEEDS;++i) {
    Seed *b=seeds+i;
    if (!b->age) continue;
    /* $85FE picks a horizontal velocity on the first landing only.
     * The terrain test precedes integration, so use the current feet. */
    s16 feet=b->y>>1;
    u16 floor=b->vy>=0 && b->x>=0 && b->x<1024 && feet>=3?
        floor_height(b->x>>2,feet-3,feet):0;
    if (floor) {
      if (b->vx!=2 && b->vx!=-2) b->vx=(stage_player.x+8)*4<b->x?-2:2;
      b->y=floor*2;
      b->vy=0;
    } else {
      if (b->vy<5) ++b->vy;
      if (!b->vy) ++b->vy;
      b->y+=b->vy;
    }
    b->x+=b->vx;
    s16 dx=(b->x>>2)-stage_player.x-8,dy=(b->y>>1)-camera_y-4;
    if (b->x< -64 || b->x>=1088 || dy< -32 || dy>256) { b->age=0; continue; }
    if (++b->age==240) { b->age=0; continue; }
    if (++b->frame==11) b->frame=0;
    dy-=stage_player.y-8;
    if (dx>=-9 && dx<=9 && dy>=-24 && dy<=24) hurt(2);
  }
  for (u8 i=0;i<PLANTS;++i) {
    const u16 *site=plant_site[i];
    StageEnemy *p=plant_slot(i);
    /* $5AE0 samples the slope before the horizontal update. Record 32
     * follows the descending ramp until it reaches the flat ledge. */
    s16 y=i==1?(p->left<384?1952:1999-(p->left>>3)):site[1];
    if (!p->hp || y-camera_y< -32 || y-camera_y>272) { p->alive=0; continue; }
    p->alive=1;
    u16 t=plant_age[i];
    if (!p->hit_flash && t<240) {
      if (t && !(t&15)) p->direction=(stage_player.x+8)*4>=p->left;
      if (t) {
        s16 next=p->left+(p->direction?1:-1);
        if (p->direction?next<=site[3]:next>=site[2]) p->left=next;
      }
      u8 a=t+p->right;
      while (a>=31) a-=31;
      plant_pose[i]=a<8?0:a<16?1:a<23?2:1;
    }
    p->x=(p->left>>2)-8;
    p->y=y-camera_y-16;
    if (p->hit_flash) continue;
    if (t>=240) {
      plant_pose[i]=t<244?3:t<248?4:t<281?5:t<285?4:3;
      if (t==248) scatter(p->left,y);
    }
    if (++plant_age[i]==287) { plant_age[i]=0; p->right=0; }
  }
}

static u8 plants_draw(u8 last)
{
  static const u16 tiles[]={1024,1040,1056,1072,1280,1296};
  for (u8 i=0;i<PLANTS;++i) {
    StageEnemy *p=plant_slot(i);
    if (!p->alive || p->y<24 || p->y>=240) continue;
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=128+p->y-16;
    sat[1]=0x0f00;
    sat[2]=0xc000|(p->hit_flash?944:tiles[plant_pose[i]]);
    sat[3]=120+p->x;
  }
  for (u8 i=0;i<SEEDS;++i) {
    Seed *b=seeds+i;
    s16 y=(b->y>>1)-camera_y;
    if (!b->age || y<=40 || y>=240) continue;
    bios_sprlist[last].next=last+1;
    ++last;
    volatile u16 *sat=(volatile u16 *)&bios_sprlist[last];
    sat[0]=112+y;
    sat[1]=0x0500;
    sat[2]=0xc000|(b->frame<6?1312:1316);
    sat[3]=120+(b->x>>2);
  }
  bios_sprlist[last].next=0;
  return last;
}
