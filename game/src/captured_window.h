#ifndef VALIS3_CAPTURED_WINDOW_H
#define VALIS3_CAPTURED_WINDOW_H

#include "scene_save.h"
#include <main/bios.h>
#include <main/io.def.h>
#include <main/memmap.h>
#include <main/vdp.h>
#include "phase2_actor.h"
#include "stage_pickups.h"

extern u8 next_module;
extern u8 res_window_player[];

/* Captured maps are streamed onto a 64-cell plane; STG1A uses one PAL 40x30
 * viewport while the older preview scenes still use two H32 32x24 windows. */
static void captured_window(u8 scene, u8 screens, u8 map_cols, u8 map_rows,
                            u16 tile_count,
                            u8 *tiles, u8 *palette, u8 *maps,
                            u8 player_frames, u8 player_line,
                            u16 spawn_x, u16 spawn_y, u16 scroll_y,
                            s16 jump_launch, u8 pal_320,
                            u8 *hud_maps, u8 hud_cols, u8 hud_rows)
{
#if defined(VALIS3_PAL)
  static vdp_reg const pal_320_registers[] = {
    VDP_REG_MODE2 | VDP_MD_DISPLAY_MODE | VDP_PAL_VIDEO |
      VDP_DMA_ENABLE | VDP_VBLANK_ENABLE,
    VDP_REG_MODE4 | VDP_MASK_WIDTH_40CELL | VDP_MASK_INTERLACE_NONE,
    VDP_REG_PL_SIZE | VDP_PL_W64 | VDP_PL_H32,
    0
  };
  static vdp_reg const h32_pal_registers[] = {
    VDP_REG_MODE2 | VDP_MD_DISPLAY_MODE | VDP_PAL_VIDEO |
      VDP_DMA_ENABLE | VDP_VBLANK_ENABLE,
    VDP_REG_MODE4,
    VDP_REG_PL_SIZE | VDP_PL_W64 | VDP_PL_H32,
    0
  };
#else
  static vdp_reg const h32_registers[] = {
    (VDP_REG_PL_SIZE & 0xFF00) | (VDP_PL_W64 | VDP_PL_H32), VDP_REG_MODE4, 0
  };
#endif
  u16 x = spawn_x, y = spawn_y;
  u8 flip = 0;
  u16 map_screen_width = (u16)map_cols << 3;
  u16 world_width = 0;
  for (u8 i = 0; i < screens; ++i) world_width += map_screen_width;
#if defined(VALIS3_PAL)
  u16 viewport_width = pal_320 ? 320 : 256;
#else
  (void)pal_320;
  u16 viewport_width = 256;
#endif
  u16 camera_center = viewport_width / 2 - 8;
  u16 max_camera = world_width > viewport_width ? world_width - viewport_width : 0;
  /* Each 64x48 actor pose uses 48 tiles; reserve one blank tile afterward. */
  u16 blank = tile_count + player_frames * 48;
  u8 jumping = 0;
  s16 jump_y = 0, jump_velocity = 0;
  bios_load_vdp_regs_default();
#if defined(VALIS3_PAL)
  bios_load_vdp_regs(pal_320 ? pal_320_registers : h32_pal_registers);
#else
  bios_load_vdp_regs(h32_registers);
#endif
  bios_vdp_disp_disable();
  stage_items_begin(scene, 0);
  stage_items_upload();
  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(0)), tiles, tile_count * 16);
  bios_dma_xfer_word_ram(to_vdp_addr(vram_addr_from_tileidx(tile_count)),
                         res_window_player, (player_frames * 48 + 1) * 16);
  bios_load_pal_update((Palette *)palette);
  bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA) | VRAM_W, 63, 31, blank);
  bios_plane_fill(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB) | VRAM_W, 63, 31, blank);
  vdp_ctrl_16 = VDP_REG_AUTOINC | 2;
  vdp_ctrl_32 = VSRAM_W;
  vdp_data_16 = scroll_y;
  /* PCE's HUD is 16 pixels below the H40 viewport origin. */
  vdp_data_16 = hud_maps ? (u16)-16 : scroll_y;
  bios_vdp_disp_enable();
  u16 map_screen_bytes = 0, map_x = 0;
  for (u8 row = 0; row < map_rows; ++row)
    map_screen_bytes += (u16)map_cols << 1;
  u8 *screen_map = maps;
  for (u8 i = 0; i < screens; ++i) {
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEA +
                              VDP_PLANE_POS(map_x, 0, Width64)) | VRAM_W,
                  map_cols - 1, map_rows - 1,
                  screen_map);
    map_x += map_cols;
    screen_map += map_screen_bytes;
  }
  if (hud_maps && hud_cols && hud_rows)
    bios_load_map(to_vdp_addr(BIOS_VDP_DEFAULT_PLANEB |
                              VDP_PLANE_POS(0, 0, Width64)) | VRAM_W,
                  hud_cols - 1, hud_rows - 1, hud_maps);

  engine_resume_position(scene, &x, &y);
  for (;;)
  {
    bios_vblank_wait_default();
    u16 previous_x = x;
    u16 pad = bios_joy1_hold & (PAD_LEFT | PAD_RIGHT);
    if (pad == PAD_LEFT) {
      flip = 1;
      x = x >= 2 ? x - 2 : 0;
    }
    if (pad == PAD_RIGHT) {
      flip = 0;
      x = x <= world_width - 18 ? x + 2 : world_width - 16;
    }
    u16 camera = x > camera_center ? x - camera_center : 0;
    if (camera > max_camera) camera = max_camera;
    u16 scroll[2] = { (u16)-camera, hud_maps ? 0 : (u16)-camera };
    bios_dma_xfer(to_vdp_addr(BIOS_VDP_DEFAULT_HSCROLL), (u8 *)scroll, 2);
    if (jump_launch && !jumping && (bios_joy1_hit & PAD_B)) {
      jumping = 1;
      jump_velocity = jump_launch; /* Signed 1/16-pixel units per frame. */
    }
    if (jumping) {
      jump_y += jump_velocity;
      jump_velocity += 4; /* 0.25 px/frame^2; a short source-matched prototype arc. */
      if (jump_y >= 0) {
        jumping = 0;
        jump_y = 0;
        jump_velocity = 0;
      }
    }
    u8 pose = jumping ? 3 : (x == previous_x ? 0 : 1 + ((x >> 4) & 1));
    draw_actor(0, tile_count + pose * 48, (s16)x - camera - (flip ? 40 : 8),
               (s16)y - 32 + jump_y / 16, 64, 48, player_line, flip, 1, 3);
    u16 on_screen_y = y + jump_y / 16;
    u8 spell = stage_spell_input();
    if (spell && !magic_fx) stage_items_cast(x, on_screen_y);
    stage_items_tick(0, x, on_screen_y + 16, 0, 1, !flip,
                     !spell && (bios_joy1_hit & (PAD_A | PAD_C)));
    stage_items_draw(3, 0, camera, 0, viewport_width);
    bios_copy_sprlist();
    if (bios_joy1_hit & PAD_START) {
      engine_save_position(scene, x, y);
      next_module = FILE_GAME_MMD;
      return;
    }
  }
}
#endif
