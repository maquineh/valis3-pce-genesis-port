#include <macros.s>
#include <sub/memmap.def.h>

GLOBAL MODULE_ROM_ORIGIN 0x10000

/* Leave bank 1 ($20000) free for movie data. */
GLOBAL MODULE_ROM_LENGTH 0xE800

GLOBAL MODULE_RAM_ORIGIN 0x1E800

GLOBAL MODULE_RAM_LENGTH 0x1800
