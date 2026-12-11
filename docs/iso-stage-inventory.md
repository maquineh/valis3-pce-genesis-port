# ISO stage inventory

Track 2 of `Valis_3_(NTSC-J)_[TJCD0009].cue` contains ten `STG` blocks of 40 user sectors (81920 B) each.  The header at `+0x10` is the stage index, `+0x11` the room/area count, `+0x13` the chapter.  Pattern data starts at logical `+0x6000`; palette data at `+0x264` and Shift-JIS text at `+0xC00`. The sector reader skips the header and ECC in every MODE1/2352 sector.

| block | sector | idx | rooms | ch | 32-byte units | save state | module |
|-------|--------|-----|-------|----|-------|------------|--------|
| STG1A | 304 | 0 | 4 | 3 | 1792 | states `*.stg1a.mc1` (fade) | `STAGE1A.MMD` |
| STG2A | 344 | 1 | 3 | 4 | 1792 | root `.mc0`, states `.mc0`/`.mc1` (room 1 + seaside) | `STAGE2.MMD` + `STAGE2A2.MMD` |
| STG2B | 384 | 2 | 2 | 4 | 1792 | root `.mc2` | `STAGE2B.MMD` |
| STG2C | 424 | 3 | 4 | 4 | 1792 | root `.mc3`, states `.mc2`/`.mc3` (dungeon + green room) | `STAGE2C.MMD` |
| STG3A | 464 | 4 | 3 | 5 | 1792 | root `.mc4`, states `.mc4` | `STAGE3A.MMD` |
| STG3B | 504 | 5 | 2 | 5 | 1792 | **no save state** | â€” |
| STG4A | 544 | 6 | 2 | 5 | 1792 | states `.mc9` | `STAGE4A.MMD` + `STAGE4AX.MMD` |
| STG4B | 584 | 7 | 3 | 5 | 1792 | **no save state** | â€” |
| STG4C | 624 | 8 | 3 | 5 | 1792 | **no save state** | â€” |
| STG5A | 664 | 9 | 4 | 6 | 1792 | **no save state** | â€” |

Tile sheets: `build/gfx/stg_inventory/<NAME>_tiles.png`; contact sheet: `build/gfx/stg_inventory/contact.png`.

STG3B, STG4B, STG4C and STG5A lack gameplay captures in the checkout. The terrain tables for all ten stages are described in [the terrain decoder](terrain-decoder.md). The final column lists the historical capture-based Mega CD modules.
