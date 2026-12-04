#ifndef VALIS3_STAGE1A_ROOM2_SCRIPT_SPRITES_H
#define VALIS3_STAGE1A_ROOM2_SCRIPT_SPRITES_H
#define STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_BASE 949
#define STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_COUNT 160
#define STAGE1A_ROOM2_SCRIPT_SPRITE_COUNT 10
#define STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE 9
typedef struct { u16 update; u8 x; u8 y; u16 tile_offset; }
  Stage1ARoom2ScriptSprite;
static const Stage1ARoom2ScriptSprite stage1a_room2_script_sprites[STAGE1A_ROOM2_SCRIPT_SPRITE_COUNT] = {
  {1, 152, 8, 0},
  {4, 152, 9, 16},
  {5, 152, 9, 32},
  {5, 14, 218, 48},
  {5, 62, 218, 64},
  {6, 14, 208, 80},
  {6, 62, 208, 96},
  {7, 14, 200, 112},
  {7, 62, 200, 128},
  {8, 152, 10, 144},
};
#endif
