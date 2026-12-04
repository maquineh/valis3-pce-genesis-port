# ISO stage inventory

Track 2 of the Japanese retail disc contains ten STG blocks of 40 MODE1 user-data sectors (81920 B) each. The extractor skips each raw sector header and ECC.

The header at +0x10 is the stage index, +0x11 is the room count, and +0x13 is the chapter.
Raw 4bpp tiles start at logical +0x6000 (sector 12) and use direct PCE tile IDs $100-$7FF; the first 1024 patterns match the STG1A and STG2A saves. Earlier +0x6E40 is the raw-track address for sector 12, not the logical payload offset.
Palette data is at +0x264; Shift-JIS text is at +0xC00.

| block | sector | idx | rooms | ch | tiles | save state | module |
|-------|--------|-----|-------|----|-------|------------|--------|
| STG1A | 304 | 0 | 4 | 3 | 1792 | states `…stg1a.mc1` | `STAGE1A.MMD` |
| STG2A | 344 | 1 | 3 | 4 | 1792 | root `.mc0`, states `.mc0`/`.mc1` (room 1 + seaside) | `STAGE2.MMD` + `STAGE2A2.MMD` |
| STG2B | 384 | 2 | 2 | 4 | 1792 | root `.mc2` | `STAGE2B.MMD` |
| STG2C | 424 | 3 | 4 | 4 | 1792 | root `.mc3`, states `.mc2`/`.mc3` (dungeon + green room) | `STAGE2C.MMD` |
| STG3A | 464 | 4 | 3 | 5 | 1792 | root `.mc4`, states `.mc4` | `STAGE3A.MMD` |
| STG3B | 504 | 5 | 2 | 5 | 1792 | **no save state** | — |
| STG4A | 544 | 6 | 2 | 5 | 1792 | states `.mc9` | `STAGE4A.MMD` + `STAGE4AX.MMD` |
| STG4B | 584 | 7 | 3 | 5 | 1792 | **no save state** | — |
| STG4C | 624 | 8 | 3 | 5 | 1792 | **no save state** | — |
| STG5A | 664 | 9 | 4 | 6 | 1792 | **no save state** | — |

Tile sheets: `build/gfx/stg_inventory/<NAME>_tiles.png`; contact sheet: `build/gfx/stg_inventory/contact.png`.

The four blocks **STG3B, STG4B, STG4C and STG5A** are present in the ISO with their raw tile bytes, palettes, text and undecoded variable/object bytes, but no save state covers them.  Their BAT is generated at runtime, so a gameplay F5 state is required to pack them like the others.
