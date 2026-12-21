#pragma once
/* PCE $7A06. Each room owns its own stream. */
static u8 stage_random(u16 *seed)
{
  u16 v=*seed*3;
  u16 next=(v&255)+129;
  u8 random=(v>>8)+v+(next>>8);
  *seed=(next<<8)|random;
  return random;
}
