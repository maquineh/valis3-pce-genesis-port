#pragma once
static u8 tower_angle(s16 dx,s16 dy)
{
  u16 x=dx<0?-dx:dx,y=dy<0?-dy:dy;
  u8 bin=7;
  if (x && y<2048) {
    y<<=4;
    if (y<16*x) bin=y<6*x?(y<3*x?0:1):(y<10*x?2:3);
    else if (y<23*x) bin=4;
    else if (y<38*x) bin=5;
    else if (x>819 || y<80*x) bin=6;
  }
  return dx<0?(dy<0?24+bin:23-bin):(dy<0?7-bin:8+bin);
}
