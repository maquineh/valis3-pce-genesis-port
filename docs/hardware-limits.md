# Mega Drive / Mega CD video target

## Display profile

The requested target is **320×240 at 50 Hz (PAL)**: 40 cells across and 30
cells high, with each cell remaining an 8×8 pixel tile. Sega's software manual
describes the 30-cell, 240-line mode as the European 50 Hz mode. At 60 Hz NTSC,
the H40 display is 320×224. A 240-line build therefore needs PAL video timing;
it cannot be treated as a region-neutral setting.

The default build remains `REGION=US`, `VIDEO=NTSC`. The build script now also
supports `-Region EU -Video PAL`; that profile sets VDP PAL timing and compiles
`STG1A` in H40/V30. The title and other scene modules still select H32. A local
EU BIOS is available at
`build/campaign-save-pal-20261203/system/bios_CD_E.bin` (MD5
`E66FA1DC5820D254611FDCDBA0662372`). A current-source Genesis Plus GX run
reports 49.701 fps. The serialized VDP registers at frame 2748 were
`R1=$7C` and `R12=$81`, confirming 320×240 active output. Rows 224–239 are
black inside the active display in both the earlier and current captures.
The check establishes the display mode; matching the scene composition is a
separate visual check. The earlier diagnostic combined US security code with
PAL VDP mode and ran at 59.923 Hz; it does not validate the EU/PAL 50 Hz target.
[Genesis Plus GX VDP timing](https://github.com/ekeeke/Genesis-Plus-GX/blob/master/core/system.c)

The source PCE viewport is 256×224 (32×28 cells). Preserve the source pixels
at 1:1 scale. The STG1A PAL profile displays a 40×30 viewport and stores a
40×32 playfield plane so its nine-pixel VSRAM offset has source rows available
above and below the visible crop. A second plane holds the 40×4-cell fixed HUD
with a 16-pixel vertical offset. Its combined art uses 221 tile/palette
variants: 188 playfield, 34 HUD, one shared. Background and HUD use palette
lines 0–2; line 3 contains the 15 nontransparent player colors plus index 0.
The 61 active slots fit within four 16-entry lines (64 CRAM entries). The source capture does not
prove that the extra playfield columns continue into the next room, so the
boundary stays an open stage-mapping item.

## VDP budgets

- The Mega Drive VDP has 64 KiB of VRAM, 64 nine-bit CRAM entries, and 8×8
  four-bit pattern tiles (32 bytes each). Plane A, Plane B, the Window plane,
  and sprites all use the same tile patterns.
- CRAM provides four 16-entry palette lines shared by backgrounds and
  sprites. Palette index zero has transparency behavior for sprites and must
  be handled as the backdrop/transparent slot during conversion. The port's
  64-color budget is therefore four shared lines, not four lines per layer.
- H40 mode provides 80 sprite entries and at most 20 sprites on a scanline.
  A composite sprite can be at most 4×4 cells. Keep per-line sprite use below
  that limit, especially for wide player and enemy frames.
- VDP DMA moves tile, map, and palette data without making the 68000 copy each
  word itself. Use it for scene loads and bounded VBlank updates; keep larger
  decompression and map construction outside the visible frame.
- Tile IDs and VDP tables share the same byte address space. Check the tile
  ranges against active plane maps, the sprite table, and the horizontal
  scroll table with [the VRAM layout checker](../tools/check_vdp_vram_layout.py).
  Supply separate layouts for groups that occupy VRAM at different times.

## Palette and tile conversion

The PCE scene captures can use many more color groups than the four Mega Drive
palette lines allow. Assign source palettes to four CRAM lines, remap pixel
indices, and duplicate a source tile when its colors need a different line.
Reserve sprite colors only after checking that the background does not use
those entries. The exact-color pack path in `tools/pack_state_window.py`
already performs palette grouping and tile variants for captured maps.

The packer accepts `--width` and `--height`; its defaults remain 32×24 for
existing scene assets. Use `--width 40 --height 32` for the current STG1A PAL
plane. Those dimensions only describe the exported crop: they do not prove
that the PCE source map contains a complete room or that two captures are
adjacent.

## CPU and Mega CD use

The main 68000 handles input, player and enemy state, collision, camera
movement, and VDP updates. Stage1A loads captured tiles/maps by VDP DMA, uses
Plane A and VSRAM for the vertical crop, Plane B for the fixed HUD, H-scroll
for the camera, and linked SAT entries for the four-piece player sprite. Four
direct H40 pose comparisons pass against the available PCE screenshots. Keep
map construction and larger asset decompression outside visible frames; use
bounded DMA for VBlank updates.
The Mega CD adds a second 68000, Word RAM, CD data access, and PCM audio, but it
does not add another display processor or relax the Mega Drive VDP's
resolution, VRAM, sprite, or color limits. Stage data can be staged in CD/Word
RAM, then transferred to the VDP by the Mega Drive side.

PAL runs at 50 Hz while the Japanese PCE source runs at 60 Hz. Movement,
animation holds, enemy timers, and invulnerability windows must be derived
from source behavior and converted deliberately; changing the refresh rate
must not silently slow the game by one sixth.

## Source reference

The Sega Genesis Software Manual identifies the CPU as the 68000, lists the
32×28 and 40×28 display modes, notes 64 colors from 512 and the 30-cell
240-line European mode, and describes the VDP's CRAM and DMA:
[Sega Genesis Software Manual (PDF)](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf).
