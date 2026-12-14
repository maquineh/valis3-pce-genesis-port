#ifndef VALIS_PHASE2_MOTION_H
#define VALIS_PHASE2_MOTION_H

/* Matches PLAYER_POSES in pack_stage_state.py. */
enum { PHASE2_PLAYER_FRAMES = 9 };
static u8 jump_extend;

static void phase2_jump(StagePhysics *player, u8 pressed, u8 held)
{
  if (pressed) jump_extend = 9;
  else if (!held || player->grounded || player->vy >= 0) jump_extend = 0;
  else if (jump_extend) {
    player->vy = -20;
    --jump_extend;
  }
}

static u8 phase2_pose(const StagePhysics *p, u8 attacking, u8 tick)
{
  static const u8 cycle[] = {5, 6, 4, 1, 2, 4};
  if (attacking || p->slide_timer) return 3;
  if (!p->grounded) return p->vy < 0 ? 7 : 8;
  return tick ? cycle[(tick - 1) >> 3] : 0;
}

#endif
