.section .rodata
#include <macros.s>
GLABEL city_street
.incbin "../res/gfx/city_street.bin"
.align 2
GLABEL city_meeting
.incbin "../res/gfx/city_meeting.bin"
.align 2
GLABEL city_fall
.incbin "../res/gfx/city_fall.bin"
.align 2
GLABEL city_roof
/* ROOF reads only the header and palette. Its planes come from city_late.
 * Keep the bank at 11 sectors so the boss tiles stay above the 128 KiB
 * DMA boundary and STAGE1 still loads in 123 sectors. */
.incbin "../res/gfx/city_roof.bin",0,134
.space 11*2048-134
.align 2
GLABEL city_combat
.incbin "../res/gfx/city_combat.bin"
.align 2

GLABEL city_late
.incbin "../res/gfx/city_late.bin"
.align 2
GLABEL city_boss
.incbin "../res/gfx/city_boss.bin"
.align 2
GLABEL city_cinema_meeting
.incbin "../res/gfx/city_cinema_meeting.bin"
.align 2
GLABEL city_cinema_fall
.incbin "../res/gfx/city_cinema_fall.bin"
.align 2

GLABEL city_boss_dialogue
.incbin "../res/gfx/city_boss_dialogue.bin"
.align 2
