/* Sector 584. Positions are relative to the scrolling camera in Q4. */
static void desert_step(void)
{
  static const u8 wings[]={58,59,60,60,61,62,62,63,60,60,61,58};
  cemetery_spawn();
  for (u8 i=0;i<8;++i) {
    GraveActor *a=&grave[i];
    if (!a->kind) continue;
    if (a->flash) { --a->flash; continue; }
    s16 dx=stage_player.x+8-a->x;
    s16 distance=dx<0?-dx:dx;
    u8 t=a->timer++;
    SkullMotion *m=&a->skull;
    ++a->tick;
    switch (a->kind) {
    case 1: {
      u8 bob=a->tick&127;
      a->frame=wings[t];
      if (t==11) a->timer=0;
      m->x+=a->flip?-8:8;
      a->y=sites[a->id].y+(bob<12?0:bob<54?1:bob<64?0:bob<76?-1:bob<118?-2:-1);
      break;
    }
    case 3:
      a->frame=t<95?41:t<100?42:t<102?43:t<105?45:t<110?48:t<114?47:t<115?45:t<120?42:41;
      if (t==120) a->timer=0;
      a->flip=dx<0;
      break;
    case 4:
      if (!a->phase) {
        a->flip=dx<0;
        if (distance>100) { a->timer=0; a->frame=70; break; }
        a->phase=1;
        m->vy=-120;
      }
      if (a->phase==1) {
        u8 f=t;
        while (f>=12) f-=12;
        a->frame=f<4?72:f<6?73:f<10?74:73;
        if (t) {
          m->y+=m->vy;
          if (m->vy<40) m->vy+=8;
        }
        a->y=m->y/16;
        if (t==41) {
          a->y=sites[a->id].y;
          a->phase=2;
          a->timer=0;
        }
      } else {
        a->frame=t<5?70:71;
        if (t==9) a->timer=0;
        m->x+=a->flip?-8:8;
      }
      break;
    case 5:
      if (!a->phase) {
        a->flip=dx<0;
        if (distance<=48) { a->phase=1; t=0; a->timer=1; }
      }
      if (a->phase) {
        a->frame=t<16?64:t<21?67:t<24?68:69;
        s16 forward=a->flip?-dx:dx;
        if (t>=24 && forward>=16 && forward<=58 &&
            stg4a_within((stage_player.y-4)*16,(a->y-18)*16,22))
          stg4a_player_damage(&stage_combat,3);
        if (t==55) { a->phase=0; a->timer=0; }
      } else {
        a->frame=t<10?64:t<18?65:t<29?66:65;
        if (t==37) a->timer=0;
        m->x+=a->flip?-8:8;
      }
      break;
    case 6:
      a->frame=50+((t>>1)&7);
      break;
    }
    a->x=camera_x+m->x/16;
  }
}
