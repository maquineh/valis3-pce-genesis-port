.section .rodata
#include <macros.s>

GLABEL res_stage2_state_tiles
.incbin "../res/gfx/hud_ink.bin",960,1248
.incbin "../res/gfx/stage2_state_tiles.bin",1248
.align 2

GLABEL res_stage2_state_pal
.byte 0
.byte 63
.incbin "../res/gfx/stage2_state_pal.bin"
.align 2

GLABEL res_stage2_state_maps
.incbin "../res/gfx/stage2_state_maps.bin"
.align 2

GLABEL res_stage2_floor
.incbin "../res/gfx/stage2_state_floor.bin"
.align 2

GLABEL res_stage2_actors
.incbin "../res/gfx/stage2_state_actors.bin"
.align 2

GLABEL res_stage2_hud
.incbin "../res/gfx/hud_ink.bin",640,320
.align 2

GLABEL res_stage2_sea
.incbin "../res/gfx/stage2_state_sea.bin"
.align 2

GLABEL res_coast_meeting
.incbin "../res/gfx/coast_meeting.bin"
GLABEL res_coast_end
.align 2

GLABEL coast_full
.incbin "../res/gfx/coast_full.bin"
.align 2
GLABEL coast_storm
.incbin "../res/gfx/coast_storm.bin"
.align 2
GLABEL coast_plants
.incbin "../res/gfx/stage2a2_state_actors.bin", 896*32, 104*32
.align 2
GLABEL stage2_hurt
.incbin "../res/gfx/stage2_hurt.bin"
