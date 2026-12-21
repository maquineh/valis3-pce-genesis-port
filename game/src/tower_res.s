.section .rodata
#include <macros.s>
GLABEL tower_data
.incbin "../res/gfx/tower.bin"
GLABEL tower_actors
.incbin "../res/gfx/stage2a2_state_actors.bin",0,13824
.incbin "../res/gfx/stage2a2_state_actors.bin",29696,1024
