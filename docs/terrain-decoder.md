# Terrain from the PC Engine executable

The ten STG blocks on data track 2 are each 40 user sectors. Coordinates in the table below are byte offsets from the STG label in the normalized 2048-byte-per-sector payload. They work for the supplied single-image CUE and the split retail BIN after accounting for INDEX 01.

| Offset | Data | Evidence |
| --- | --- | --- |
| `0x0264` | VCE palette words, little-endian | Direct comparison with the captured VCE color table. The game changes some entries during play and fades. |
| `0x07E4` | Little-endian sprite frame pointers in the CPU's `$A000` stage bank | The retail lookup at `$7952` handles the low and high halves of the index. The SAT writer at `$D4BE` consumes a piece count followed by five bytes per piece. The report preserves 987 indices including aliases, the original bytes and source offsets. |
| `0x2000` | 16×16 grid of screen IDs, row-major | Game code at `$5D39` calls `$5FAE` and reads `$A000,Y` with the terrain bank mapped. Zero denotes an empty position. |
| `0x2100` | 256 metatile property IDs | `$5F64` resolves the page and cell, then reads `$A100,Y`. For IDs below 19 it reads the result from `$5F9B,Y`. Individual hazard meanings require observation in gameplay. |
| `0x2200` | 256 metatiles, four 16-bit BAT words per entry | `$5EED` multiplies the cell byte by eight and produces a pointer starting at `$A200`. The row writer at `$5D9F` transfers the top pair of words. The second pass uses the pair four bytes later. |
| `0x2A00` | First 16×16 page of metatile IDs | For page ID 1, `$5FBE` computes `$AA00`. Each additional ID advances the source by 256 bytes. |
| `0x6000` | Terrain patterns for VDC tile IDs `$100–$2FF` | All referenced terrain words across the ten stages address this range. Source bytes compare directly with captured VDC patterns beginning at VRAM byte offset `$2000`. |

The HuC6280 code is in the track-2 overlay at sector 32, loaded at CPU address `$4000`. The stage header and terrain data use successive bank mappings. For example, CPU address `$A000` can hold either the stage label or the page grid. A CPU address alone cannot identify a disc byte.

## Checks

`tools/test_pce_terrain.py` executes the retail row reader on all 16 rows of every referenced page, including the empty-page branch, and checks the four BAT words reached by each nonempty cell. It also executes the retail property reader for a cell on every occupied page row. `tools/pce_stage_tables.py --check-states` reads the camera position from work RAM and compares the resulting words with the circular 64×64 BAT in each saved VDC. It skips empty positions, where the engine can draw fallback tiles.

| Source | STG1A | STG2A | STG2B | STG2C | STG3A | STG3B | STG4A | STG4B | STG4C | STG5A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Occupied page IDs | 20 | 35 | 22 | 26 | 34 | 42 | 23 | 30 | 34 | 43 |
| Matched capture words | 1,088 | 3,200 | 1,088 | 3,268 | 2,244 | — | 1,088 | — | — | — |

## Sega CD conversion

The generator deduplicates packed 4bpp target tiles and writes big-endian VDP tile and palette words. The SGDK viewer reads the compact grid, page bytes and four-word metatiles directly. Its terrain mode displays the base stage bank and pans through the world. Animated palette writes, actors, effects, collision responses and scrolling driven by a player require additional engine work.

Four Genesis palette lines are available. The generator evaluates the source lines used by the terrain and chooses the set of at most four with the smallest weighted color error. Pixels from a discarded line map to colors on a retained line. Transparent pixels keep index zero. The scene metadata counts opaque pixels that changed color across occupied pages. For these inputs the counts are 2,656 in STG1A, 3,717 in STG2C and 545 in STG5A. The other seven stages retain every opaque base-terrain pixel color. The source word report preserves the original palettes' tile references independently of this target conversion.
