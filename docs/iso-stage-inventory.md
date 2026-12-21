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

## Historical prototype T62

`tools/pack_late_rooms.py` reads the local raw data track and verifies the four block
signatures at sectors 504, 584, 624 and 664. It emits two 64 x 32 tile planes,
a shared collision header, and palettes for each room. The layouts, ramps,
patrol ranges and shot patterns are authored for this prototype. The two crypt
rooms reuse captured 4A enemies. The other two reuse the 3A guard.
Inventory slots 13 through 16 hold pickup masks without extending the BRAM record.

* The 2C dungeon now leads through the green room and corridor to the boss.
* 3A leads to 3B, then 4A, 4B, 4C and 5A. Clearing 5A returns to the title.
* From CITY press Left 7, 6, 5 or 4 times to start 3B, 4B, 4C or 5A respectively.

Genesis Plus GX PAL and NTSC checks used `tools/test_late.py` with each
`--room 1` through `--room 4`, both with and without `--exit`. All four
exits passed in both regions, with a maximum of 45 colors including transitions.
`tools/test_waterfall.py` recorded eight landing heights and 54 colors in both regions.
`tools/test_story_subtitles.py` passed 62 cues and another 19 with `--rescue`
on NTSC. The window now uses a dedicated blank glyph and the display waits
for a complete first frame. These checks do not cover tearing at every cut.

Still to verify against gameplay captures are the actual room maps, original
spawn tables, attack cadence, remaining boss encounters and ending. Test a
continuous run through the entire campaign and BRAM reloads on hardware.

## Runtime map recovery T67

The room initializer at $42A3 also accepts the local STG3B, 4B, 4C and
5A blocks when a copy of the 3A capture provides the resident engine.
The new sector mode in `tools/probe_stg1a_rooms.py` loads block bytes
0..$5FFF in CD RAM at $A000 and $6000..$13FFF in VRAM at $2000.
Spawn overrides affect only the emulated copy. VDC scroll registers
still reflect the original capture. Read the BAT using the sampled
world coordinates, wrapping every 64 tile rows and columns.

* `tools/pack_tower.py` samples ten 256px bands of room 0 in 5A. It
  extracts 146 tiles and derives landing and spike masks from the BAT.
  The cartridge planes use a 64-row foreground ring and a rear wall
  scrolling at half speed. The arch leads to room 1.
* `tools/pack_late_rooms.py` packs the first 512px of room 0 in 3B, 4B,
  4C and room 1 in 5A. The backgrounds use two palette lines, leaving
  two lines for actors. Layer separation, scroll ratios, movement,
  enemies and collision rules remain adaptations.
* From CITY press Left eight times for the shaft, seven for 3B,
  six for 4B, five for 4C or four for the 5A corridor.

Genesis Plus GX T67 checks in PAL and NTSC used `tools/test_late.py`
with rooms 1 through 4, with and without `--exit`. The maximum across
these runs was 46 colors. Enabling the display during blanking fixed
a 69-color frame on the previous build at the 3B to 4A transition.
`tools/test_tower.py` checked 31 landings and the handoff to room 1 in
both regions, peaking at 35 colors. The `--spikes` variant exercises the
trap at y=800. No PCE replay equivalence is implied by controller tests.

Remaining work includes extending the horizontal strips, the later
rooms and encounters, original enemy placement and movement, and
the ending. These tests do not verify continuous play from stage 2.
