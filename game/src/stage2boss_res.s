.section .rodata
.balign 2
.global stage2_boss_tiles, stage2_boss_pal
/* Contiguous VRAM patterns: boss, fire, full health cell, empty cell. */
stage2_boss_tiles:
.incbin "res/gfx/stage2_boss_tiles.bin"
.incbin "res/gfx/stage2_boss_fire_tiles.bin"
.fill 32, 1, 0xcc
.zero 32
stage2_boss_pal:
.byte 0, 63
.incbin "res/gfx/stage2_boss_pal.bin"

.globl boss_valna
boss_valna:
.incbin "res/gfx/keep_valna.bin"
