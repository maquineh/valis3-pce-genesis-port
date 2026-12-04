# STG stage-block format and the real Stage 2 snapshot

## Disc layout

`Valis III (Japan).cue` is a per-track cue with 72 tracks.  Tracks 2, 6, 8,
10, ..., 72 are MODE1/2352 data tracks; the rest are CD-DA.  Track 2 INDEX 01
is absolute MSF `00:47:65` = LBA 3440; its file keeps a 225-sector pregap at
the front (`INDEX 00`), so `build/retail/*Track 02*.bin[225:]` is the data-only
track used by the emulator.

The emulator's `DINFO` previously knew only tracks 1 and 2.  The game asks for
track 6 (the ADPCM sample track) after the act-title card, received MSF
`00:00:00`, computed base `-150` and read audio from the lead-in forever.  The
real 72-track TOC is now built by `tools/valis_toc.py` and served by
`tools/valis_disc.py`; `pce_system.py` returns it from the `0xDE` DINFO
command.  With that fix the game reads track 6 at LBA 24427 (24+20+32
sectors), runs the BIOS `ad_trans` transfer and starts the CD-DA music, so the
lead-in loop is gone.

A Mednafen state (`Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.mc0`)
was supplied and decoded (see `tools/pce_state.py`).  It reveals the real
Stage 2 state:

```
BaseRAM    @ 0x031029   8192 B   work RAM
CDRAM      @ 0x045615  65536 B   CD-ROM2 code/data RAM (Mapped at $100000)
VRAM       @ 0x033B0C  65536 B   64 KiB VRAM (16-bit LE words)
color_table@ 0x033260   1024 B   512 CRAM words (16-bit LE)
```

The state has `STG2A` at CDRAM offset `0xA000`, MPR `FF F8 80 81 82 85 83 00`,
BG scroll `X=39 Y=500`, and a BAT with 84 distinct tiles using palettes
`0,5,6,7,8,14,15`.  `tools/extract_state_stage2.py` writes the live
`vram.bin`, `cram.bin`, `bat.bin` and `cdram.bin` plus `summary.json` to
`build/state_stage2/`.

> Note: the state's `SysCardRAM` section is all zero; Valis III is a CD-ROM²
> title, so its code/data live in the 64 KiB `CDRAM`, not in the Super CD RAM.

## The ten stage blocks

The data track contains exactly ten `STG` blocks, all on track 2:

| name | sector | name | sector |
|------|--------|------|--------|
| STG1A | 304 | STG4A | 544 |
| STG2A | 344 | STG4B | 584 |
| STG2B | 384 | STG4C | 624 |
| STG2C | 424 | STG5A | 664 |
| STG3A | 464 | | |
| STG3B | 504 | | |

Each block is exactly **40 user sectors = 81920 bytes** and starts with its
ASCII name.  Verified layout (`tools/extract_stg_assets.py`):

```
+0x000  header
+0x200  palette / colour tables (live CRAM words start around +0x264)
+0x800  high-entropy data region (runtime role not identified)
+0xC00  Shift-JIS stage text
+0x1000 variable stage data (object/level-looking records mixed with other content)
+0x6000 raw 4bpp tile patterns, 32 bytes per tile, direct PCE indices from $100
```

There are **1792 tiles** in every block (0x14000 - 0x6000 = 0xE000 bytes),
corresponding to direct PCE tile indices 0x100-0x7FF. The raw track-relative
offset +0x6E40 used by earlier extracts was the physical position of sector
12 (12 × 2352); its logical user-data offset is +0x6000 (12 × 2048). The
two offsets refer to the same sector boundary in different address spaces.

The corrected extraction reads each MODE1 sector's 2048-byte payload and
matches tiles by direct index against both supplied gameplay states. The first
1024 tiles match PCE VRAM 0x100-0x4FF exactly in STG1A and STG2A. Across all
1792 patterns, 1087 STG1A and 1063 STG2A tiles match their corresponding VRAM
indices in those snapshots. Later patterns can belong to other rooms or
runtime variants, so this is not a complete runtime tile-load trace.

The palette at `+0x264` is the same table family as the live CRAM: 61 of 64
16-byte CRAM chunks are found in that palette region of STG2A.

The gameplay BAT is generated at runtime and has not been matched to a raw
region in these blocks. The `$9366` decoder in the sector-1000 loader expands
an 8 KiB tile window from a CD stream, but its input has not been tied to the
`+0x800` region or the variable data beginning at `+0x1000`. That region is
not a verified fixed-width record table: the ten blocks differ, and some
contain Shift-JIS text there. These regions remain candidates for further
tracing. The raw tile and palette data for all ten `STG` blocks are already
extracted.

## Tools

```
python3 tools/extract_stg_assets.py     # ten blocks -> build/stg_extract/
python3 tools/extract_state_stage2.py   # live Stage 2 -> build/state_stage2/
python3 tools/render_pce_state.py STATE.mcX [OUTPUT.png] [--atlas SPRITES.png]
python3 tools/valis_toc.py              # 72-track absolute TOC
python3 tools/run_full_disc.py          # full-disc run (track 6 / ADPCM)
python3 tools/run_until_stage.py        # long boot; reports watched STG reads
python3 tools/pce_state.py STATE.mc0    # list Mednafen state variables
```

If `build/retail/` is absent, TOC and sector reads fall back to the local
`build/extracted/` manifest, data-track BINs, and audio WAVs. A long run that
does not request the STG LBA ranges only establishes that this boot path has
not reached those reads; the gameplay BAT decoder is still open.

`render_pce_state.py` draws a 256x224 reference frame from a Mednafen state,
including the captured SAT sprites. `--atlas` also writes the nonempty SAT
entries with their indices, positions, pattern pointers and attributes. It is a
static inspection tool: it does not run the PCE CPU or reproduce display
timing, and should be used to classify captured sprites before packing art
rather than as a gameplay test.

## Port integration (Stage 2, verified)

`tools/pack_stage_state.py` turns the captured Stage 2 snapshot into the
Mega CD resource format:

```
game/res/gfx/stage2_state_tiles.bin   46 tiles / 1472 B
game/res/gfx/stage2_state_maps.bin    4 screens x 32x24 / 6144 B
game/res/gfx/stage2_state_pal.bin     4 MD palettes / 128 B
```

`game/src/stage2_state.c` + `stage2_state_res.s` build `STAGE2.MMD`
(9084 B).  `game/src/spx.c` registers `"STAGE2.MMD;1"` as module 3 and
`game.c` jumps to it after START.  The final disc was rebuilt with
`tools/build_megacd.ps1` -> `tools/mcd_make_disc.py`; `tools/verify_all.py`
reports 41 PASS / 0 FAIL and the data ISO contains `STAGE2.MMD`.

Save-state BAT captures are available for STG1A (one static shrine view),
STG2A/B/C, STG3A and STG4A. STG1A still needs the other three areas and live
gameplay behavior; STG3B, STG4B/C and STG5A have no save states. The corrected
raw tile/palette extraction does not recover a room BAT by itself; see
stage-status.md for the current module inventory.

## Correction: logical stage tile offset (2026-12-03)

The earlier stage extraction sliced 0x14000 consecutive bytes from the raw
2352-byte track after one sector header. That crossed each MODE1 header/ECC.
The corrected tools/cd_data.py reader concatenates the 40 user-data payloads.
The tile bank begins at logical payload offset +0x6000 (sector 12), not
+0x6E40; +0x6E40 is the corresponding physical raw-track offset. The correct
bank contains 1792 tiles, and the variable/object-data slice ends at +0x6000.

After this correction, the STG1A 32×24 candidate at +0x29F0 has 167 cells
whose tile patterns map directly to the captured VRAM, but zero exact BAT
cells in every tested save-state window. The Stage 2 candidate word region
+0x27C8..+0x6000 has no long run matching the captured BAT (best run: two
words). These are not recovered room maps; map/object decoding remains open.
