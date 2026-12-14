#include <macros.s>
#include <system.macros.s>
#include <init.macros.s>

.section .init

GLABEL init
  DISABLE_INTERRUPTS
  BASIC_INIT
  move.l   sp, d0
  move.l   d0, stage1a_saved_stack_pointer
  /* The BIOS stack can descend into its palette cache at $FFFB80. */
  move.l   #0x00FFF500, sp
  jsr      main
  move.l   stage1a_saved_stack_pointer, sp
  rts
