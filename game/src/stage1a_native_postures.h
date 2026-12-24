#ifndef VALIS3_STAGE1A_NATIVE_POSTURES_H
#define VALIS3_STAGE1A_NATIVE_POSTURES_H

/* Generated from retail bank $84 and native SAT by pack_stg1a_native_postures.py. */
#define STAGE1A_POSTURE_TILE_BASE 644
#define STAGE1A_POSTURE_TILE_COUNT 128
#define STAGE1A_POSTURE_JUMP 0
#define STAGE1A_POSTURE_FALL 1

typedef struct { u8 tile; s8 x, y; u8 width, height; } Stage1APosturePiece;
typedef struct { u8 first, count; } Stage1APostureFrame;

static const Stage1APosturePiece stage1a_posture_pieces[] = {
  {0, -8, -24, 16, 16},
  {4, -16, -40, 32, 16},
  {12, -16, -56, 32, 16},
  {20, -9, -24, 16, 16},
  {24, 0, -40, 16, 16},
  {28, -16, -40, 16, 16},
  {12, -16, -56, 32, 16},
  {32, -14, -40, 32, 32},
  {48, 18, -32, 16, 16},
  {52, -14, -24, 32, 16},
  {60, 2, -40, 16, 16},
  {64, -14, -40, 16, 16},
  {68, -16, -56, 32, 16},
  {76, -32, -48, 16, 16},
  {80, -16, -40, 32, 32},
  {76, -32, -48, 16, 16},
  {80, -16, -40, 32, 32},
  {20, -9, -24, 16, 16},
  {96, -16, -40, 32, 16},
  {104, -16, -56, 32, 16},
  {20, -9, -24, 16, 16},
  {96, -16, -40, 32, 16},
  {48, 16, -48, 16, 16},
  {64, -16, -56, 16, 16},
  {60, 0, -56, 16, 16},
  {68, -16, -72, 32, 16},
  {20, -9, -24, 16, 16},
  {112, -16, -40, 32, 16},
  {76, -32, -64, 16, 16},
  {120, -16, -56, 32, 16},
  {20, -9, -24, 16, 16},
  {112, -16, -40, 32, 16},
  {76, -32, -64, 16, 16},
  {120, -16, -56, 32, 16},
};

static const Stage1APostureFrame stage1a_posture_frames[] = {
  {0, 3},
  {3, 4},
  {7, 1},
  {8, 4},
  {12, 3},
  {15, 2},
  {17, 3},
  {20, 5},
  {25, 5},
  {30, 4},
};

static const u8 stage1a_attack_durations[3][4] = {
  {4, 4, 3, 12},
  {6, 3, 4, 10},
  {6, 3, 4, 10},
};

static const u8 stage1a_standing_attack_frames[4] = {0, 4, 8, 11};
#endif
