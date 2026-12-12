/* Four STG1A room BATs captured by the PCE room initializer. The room packer
 * shares palette lines 0-2 with the HUD and reserves line 3 for Valis. */

.section .rodata
#include <macros.s>

GLABEL res_stage1a_state_tiles
.incbin "../res/gfx/stage1a_state_tiles.bin"
.align 2

GLABEL res_stage1a_room2_script_maps
.incbin "../res/gfx/stage1a_room2_script_maps.bin"
.align 2

GLABEL res_stage1a_room2_script_tiles
.incbin "../res/gfx/stage1a_room2_script_tiles.bin"
.align 2

GLABEL res_stage1a_room2_script_sprites
.incbin "../res/gfx/stage1a_room2_script_sprites.bin"
.align 2

GLABEL res_stage1a_room2_script_intro_pal
.incbin "../res/gfx/stage1a_room2_script_intro_pal.bin"
.align 2

GLABEL res_stage1a_room2_script_pal
.incbin "../res/gfx/stage1a_room2_script_pal.bin"
.align 2

GLABEL res_stage1a_room2_script_pal_late
.incbin "../res/gfx/stage1a_room2_script_pal_late.bin"
.align 2

GLABEL res_stage1a_room1_event_tiles
.incbin "../res/gfx/stage1a_room1_event_tiles.bin"
.align 2

GLABEL res_stage1a_room1_type18_pal
.incbin "../res/gfx/stage1a_room1_type18_pal.bin"
.align 2

GLABEL res_stage1a_room2_event_tiles
.incbin "../res/gfx/stage1a_room2_event_tiles.bin"
.align 2

GLABEL res_stage1a_room2_late_event_tiles
.incbin "../res/gfx/stage1a_room2_late_event_tiles.bin"
.align 2

GLABEL res_stage1a_room0_pal
.incbin "../res/gfx/stage1a_room0_pal.bin"
.align 2
GLABEL res_stage1a_room1_pal
.incbin "../res/gfx/stage1a_room1_pal.bin"
.align 2
GLABEL res_stage1a_room2_pal
.incbin "../res/gfx/stage1a_room2_pal.bin"
.align 2
GLABEL res_stage1a_room3_pal
.incbin "../res/gfx/stage1a_room3_pal.bin"
.align 2
GLABEL res_stage1a_room3_type2_pal
.incbin "../res/gfx/stage1a_room3_type2_pal.bin"
.align 2

GLABEL res_stage1a_room0_map
.incbin "../res/gfx/stage1a_room0_map.bin"
.align 2
GLABEL res_stage1a_room1_map
.incbin "../res/gfx/stage1a_room1_map.bin"
.align 2
GLABEL res_stage1a_room2_map
.incbin "../res/gfx/stage1a_room2_map.bin"
.align 2
GLABEL res_stage1a_room3_map
.incbin "../res/gfx/stage1a_room3_map.bin"
.align 2

GLABEL res_stage1a_room0_stream_map
.incbin "../res/gfx/stage1a_room0_stream_map.bin"
.align 2
GLABEL res_stage1a_room3_stream_map
.incbin "../res/gfx/stage1a_room3_stream_map.bin"
.align 2

GLABEL res_stage1a_room0_hud
.incbin "../res/gfx/stage1a_room0_hud.bin"
.align 2
GLABEL res_stage1a_room1_hud
.incbin "../res/gfx/stage1a_room1_hud.bin"
.align 2
GLABEL res_stage1a_room2_hud
.incbin "../res/gfx/stage1a_room2_hud.bin"
.align 2
GLABEL res_stage1a_room3_hud
.incbin "../res/gfx/stage1a_room3_hud.bin"
.align 2

GLABEL res_window_player
.incbin "../res/gfx/stage1a_state_actors.bin"
.zero 32
.align 2

GLABEL res_stage1a_action_sprites
.incbin "../res/gfx/stage1a_action_sprites.bin"
.align 2

GLABEL res_stage1a_type2_sprites
.incbin "../res/gfx/stage1a_type2_sprites.bin"
.align 2

GLABEL res_stage1a_room1_walk_tiles
.incbin "../res/gfx/stage1a_room1_walk_tiles.bin"
.align 2

/* Area 4 follows the transformation and uses the native armored bank. */
GLABEL res_stage1a_room3_walk_tiles
.incbin "../res/gfx/stage1a_room3_walk_tiles.bin"
.align 2

GLABEL res_stage1a_native_postures
.incbin "../res/gfx/stage1a_native_postures.bin"
.align 2
