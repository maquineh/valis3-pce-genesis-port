# Mega Drive / Mega CD video target

## Display profile

The confirmed target is **US/NTSC at 60 Hz**. For stable Mega Drive output,
`STG1A` uses H40/V28: 320×224 active pixels, or 40×28 cells. Sega's hardware
manual documents the V30 240-line mode as valid only when PAL is selected; keep
V30 out of the NTSC build. Earlier EU/PAL captures remain useful for asset and
sprite comparisons, but they do not validate NTSC timing.

The target build is `REGION=US`, `VIDEO=NTSC`. `STG1A` selects H40 without the
PAL V30 bit and advances one source update per VBlank. Other scene modules and
the title still use H32. Earlier EU/PAL captures used a local EU BIOS at
`build/campaign-save-pal-20261203/system/bios_CD_E.bin` (MD5
`E66FA1DC5820D254611FDCDBA0662372`) and ran at 49.701 fps. Those captures
establish the EU/PAL mode only; they do not validate the standard NTSC target.
The earlier diagnostic combined US security code with PAL VDP mode and ran at
59.923 Hz. The check establishes display mode; matching scene composition is a
separate visual check.
[Genesis Plus GX VDP timing](https://github.com/ekeeke/Genesis-Plus-GX/blob/master/core/system.c)

The source PCE viewport is 256×224 (32×28 cells). Preserve the source pixels
at 1:1 scale. The STG1A H40 profile displays a 40×28 viewport. Its static
rooms use a 40×32 playfield and a second plane for the 40×4-cell fixed HUD.
The scripted room 2 instead scrolls a 40-column crop of a 64×64 plane; both
planes select the same double-buffered map and the fixed HUD uses the top six
rows of the Window plane. Its combined static-room art uses 221 tile/palette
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
- H40 mode provides 80 sprite entries and at most 20 sprites or 320 sprite
  pixels on a scanline. Sprite widths consume that pixel budget even when
  some pixels are transparent. A composite sprite can be at most 4×4 cells.
  Check both per-line limits, especially for layered actor frames.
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
movement, and VDP updates. Stage1A loads captured tiles/maps, uses VSRAM for
the vertical crop, H-scroll for the camera, and linked SAT entries for player
and event sprites. The scrolling scripted room uses the Window plane for its
HUD; the static rooms use Plane B. Four
direct H40 pose comparisons pass against the available PCE screenshots. Keep
map construction and larger asset decompression outside visible frames; use
bounded DMA for VBlank updates.
The Mega CD adds a second 68000, Word RAM, CD data access, and PCM audio, but it
does not add another display processor or relax the Mega Drive VDP's
resolution, VRAM, sprite, or color limits. Stage data can be staged in CD/Word
RAM, then transferred to the VDP by the Mega Drive side.

US/NTSC runs at approximately 60 Hz, matching the Japanese PCE source cadence.
Movement, animation holds, enemy timers, and invulnerability windows should
advance one source update per VBlank unless source evidence shows otherwise.

## Source reference

The Sega Genesis Software Manual identifies the CPU as the 68000, lists the
32×28 and 40×28 display modes, notes 64 colors from 512 and the 30-cell
240-line European mode, and describes the VDP's CRAM and DMA:
[Sega Genesis Software Manual (PDF)](https://segaretro.org/images/9/95/GenesisSoftwareManual.pdf).
Sega's 32X Hardware Manual says V30's 240-line mode is valid only when PAL is
selected: [Sega 32X Hardware Manual (PDF)](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf).
