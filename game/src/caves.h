/* Sector 624. Q4 motion stays relative to the camera, including
 * the right half of the 4096-pixel cave. */
static void ice_burst(GraveActor *a,s16 landing)
{
  static const s8 vx[]={-18,18,-22,22};
  u8 j=0;
  for (u8 i=0;i<10 && j<4;++i) if (!sand[i].vx) {
    sand[i].x=a->x*16;
    sand[i].y=landing*16;
    sand[i].vx=vx[j];
    sand[i].vy=j<2?-44:-22;
    ++j;
  }
  a->kind=0;
}

static void cave_step(void)
{
  cemetery_spawn();
  sand_move();
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    if (!a->kind) continue;
    if (a->flash) { --a->flash; continue; }
    SkullMotion *m=&a->skull;
    s16 dx=stage_player.x+8-a->x;
    s16 distance=dx<0?-dx:dx;
    u8 t=a->timer++;
    ++a->tick;
    switch (a->kind) {
    case 3:
      if (!a->phase) {
        a->frame=41;
        a->flip=dx<0;
        if (distance>64) { a->timer=0; break; }
        a->phase=1;
      }
      if (t<120) {
        if (!(t&15)) a->flip=dx<0;
        u8 f=t;
        while (f>=50) f-=50;
        a->frame=f<17?41:f<25?42:f<42?43:42;
        if (t) {
          s16 nx=m->x+(a->flip?-8:8);
          s16 world=camera_x+nx/16;
          u16 floor=world>0 && world<width?support(world):0;
          if (floor && stg4a_within(floor*16,m->y,8)) {
            m->x=nx;
            m->y=floor*16;
          }
        }
      } else {
        a->frame=t<127?44:t<131?45:46;
        s16 forward=a->flip?-dx:dx;
        if (t>=131 && forward>=10 && forward<=50 &&
            stg4a_within(m->y-512,(stage_player.y-8)*16,30))
          stg4a_player_damage(&stage_combat,sites[a->id].damage);
        if (t==162) a->timer=0;
      }
      break;
    case 4: {
      if (!t && a->tick==1) { m->vx=-16; m->vy=16; }
      a->frame=t==11?51:52+(t>>1);
      if (t==11) a->timer=0;
      s16 world=camera_x+(m->x+m->vx)/16;
      if (world<=8 || world>=width-8) m->vx=-m->vx;
      m->x+=m->vx;
      u16 floor=support(camera_x+m->x/16);
      if ((m->vy>0 && floor && m->y>=floor*16) ||
          (m->vy<0 && m->y<=64*16)) m->vy=-m->vy;
      m->y+=m->vy;
      break;
    }
    case 5:
      a->frame=49+(((a->tick)>>1)&1);
      if (a->tick==1) m->y-=12;
      else if (t<=33 || t>=124) m->x-=12;
      else if (t<=56) m->y+=12;
      else if (t<=100) m->x+=12;
      else m->y-=12;
      if (t==133) a->timer=0;
      break;
    case 6: {
      /* Terrain corrections observed at 12, 17 and 36 in both directions. */
      u8 slope=room==0 && a->id==0;
      u8 cliff=room==0 && a->id==5;
      s16 floor=sites[a->id].y;
      if (!a->phase) {
        a->frame=58;
        m->y=(floor+(slope?12:room==1?-4:0))*16;
        if (distance>96) { a->timer=0; break; }
        a->flip=dx<0;
        m->vx=a->flip?-32:32;
        m->vy=-120;
        a->phase=1;
      }
      a->frame=t<5?59:t<21?60:t<24?61:62;
      u8 duration=slope?(a->flip?38:50):room==1?(a->flip?50:76):cliff && !a->flip?55:42;
      if (t==duration) {
        if (room==1) floor+=a->flip?16:80;
        else if (!a->flip && (slope || cliff)) floor+=32;
        ice_burst(a,floor);
        continue;
      }
      if (t) {
        m->x+=m->vx;
        m->y+=m->vy;
        if (m->vy<40) m->vy+=m->vy==-8?16:8;
      }
      break;
    }
    case 7:
      a->frame=68;
      a->flip=0;
      break;
    }
    a->x=camera_x+m->x/16;
    a->y=m->y/16;
  }
}
