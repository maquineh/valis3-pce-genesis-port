.section .rodata
#include <macros.s>

GLABEL path_actors
.incbin "../res/gfx/stage2b_state_actors.bin"
GLABEL lake_actors
.incbin "../res/gfx/forest_actors.bin"
GLABEL lake_cham
.incbin "../res/gfx/lake_cham.bin"
GLABEL path_room
.incbin "../res/gfx/forest.bin"
.align 2
