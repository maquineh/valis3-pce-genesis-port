/* Four STG1A room BATs captured by the PCE room initializer. The room packer
 * shares palette lines 0-2 with the HUD and reserves line 3 for Valis. */

.section .rodata
#include <macros.s>

GLABEL res_stage1a_state_tiles
.incbin "../res/gfx/stage1a_state_tiles.bin"
.align 2

GLABEL res_stage1a_clock_tiles
.incbin "../res/gfx/stage1a_clock_tiles.bin"
.align 2

GLABEL res_stage1a_room2_native_maps
.incbin "../res/gfx/stage1a_room2_native_maps.bin"
.align 2

GLABEL res_stage1a_room2_native_tiles
.incbin "../res/gfx/stage1a_room2_native_tiles.bin"
.align 2

GLABEL res_stage1a_room2_native_intro
.incbin "../res/gfx/stage1a_room2_native_intro.bin"
.align 2

GLABEL res_stage1a_room2_script_intro_pal
.incbin "../res/gfx/stage1a_room2_script_intro_pal.bin"
.align 2

GLABEL res_stage1a_room2_native_hud_tiles
.incbin "../res/gfx/stage1a_room2_native_hud_tiles.bin"
.align 2

GLABEL res_stage1a_room2_native_hud_maps
.incbin "../res/gfx/stage1a_room2_native_hud_maps.bin"
.align 2

GLABEL res_stage1a_room2_native_scroll
.incbin "../res/gfx/stage1a_room2_native_scroll.bin"
.align 2

GLABEL res_stage1a_room2_native_colors
.incbin "../res/gfx/stage1a_room2_native_colors.bin"
.align 2

GLABEL res_stage1a_room2_native_pal_late
.incbin "../res/gfx/stage1a_room2_native_pal_late.bin"
.align 2

GLABEL res_stage1a_room2_early_event_tiles
.incbin "../res/gfx/stage1a_room2_early_event_tiles.bin"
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

/* Room zero always streams its map. */
.align 2
GLABEL res_stage1a_room1_map
.incbin "../res/gfx/stage1a_room1_map.bin"
.align 2
GLABEL res_party_spells
.incbin "../res/gfx/stage1a_party_spells.bin"
.align 2

GLABEL res_stage1a_room0_stream_map
.incbin "../res/gfx/stage1a_room0_stream_map.bin"
.align 2
GLABEL res_roof_poses
.incbin "../res/gfx/stage1a_roof_poses.bin"
.align 2
GLABEL res_roof_motion
.incbin "../res/gfx/stage1a_roof_motion.bin"
.align 2
GLABEL res_roof_walk
.incbin "../res/gfx/stage1a_roof_walk.bin"
.align 2
GLABEL res_roof_pal
.incbin "../res/gfx/stage1a_lit_pal.bin"
.align 2
GLABEL res_roof_map
.incbin "../res/gfx/stage1a_lit_map.bin"
.align 2
GLABEL res_roof_floor
.incbin "../res/gfx/stage1a_roof_floor.bin"
.align 2
GLABEL res_roof_tiles
.incbin "../res/gfx/stage1a_lit_tiles.bin"
.incbin "../res/gfx/stage1a_roof_tiles.bin",10816
.align 2
GLABEL res_roof_boss_pal
.incbin "../res/gfx/stage1a_roof_boss_pal.bin"
.align 2

GLABEL res_stage1a_room0_hud
.incbin "../res/gfx/stage1a_room0_hud.bin"
.align 2
GLABEL res_stage1a_room1_hud
.incbin "../res/gfx/stage1a_room1_window.bin"
.align 2
GLABEL res_stage1a_room2_hud
.incbin "../res/gfx/stage1a_room2_hud.bin"
.align 2
GLABEL res_stage1a_room3_hud
.incbin "../res/gfx/stage1a_lit_hud.bin"
.align 2

GLABEL res_window_player
.incbin "../res/gfx/stage1a_state_actors.bin"
.zero 32
.align 2

GLABEL res_stage1a_action_sprites
.incbin "../res/gfx/stage1a_roof_actions.bin",0,208*32
.align 2

GLABEL res_roof_rescue
.incbin "../res/gfx/stage1a_rescue.bin"
.align 2
GLABEL res_roof_bursts
.incbin "../res/gfx/stage1a_roof_bursts.bin"
.align 2

GLABEL res_stage1a_room1_walk_tiles
.incbin "../res/gfx/stage1a_room1_walk_tiles.bin"
.align 2

.align 2
GLABEL res_roof_spells
.incbin "../res/gfx/stage1a_roof_spells.bin"
