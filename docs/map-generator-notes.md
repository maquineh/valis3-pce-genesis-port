# Historical STG BAT generator experiments

The terrain decoder is now implemented and checked against both the executable and captured VRAM. See [Terrain from the PC Engine executable](terrain-decoder.md). The unsuccessful experiments below explain the earlier hypotheses.

The earlier extraction treated a raw 2352-byte track as a contiguous
2048-byte payload stream. Its +0x6E40 logical tile offset, 1678-tile count,
802/1678 content-match result, and raw-map scores are superseded.

The corrected reader in tools/cd_data.py concatenates all 40 MODE1 user
payloads. Tile patterns start at logical +0x6000 (sector 12) and use direct
PCE indices $100-$7FF: 1792 tiles per block. The first 1024 tiles match the
STG1A and STG2A save VRAM indices $100-$4FF exactly; direct matches across
all 1792 tiles are 1087 for STG1A and 1063 for STG2A.

The corrected Stage 2 candidate word region +0x27C8..+0x6000 converts 1665
of 7196 words to captured tile indices, but its longest consecutive BAT run
is only two words. The STG1A 32×24 candidate at +0x29F0 resolves 167/768
cells against the save VRAM and has zero exact BAT cells. Neither region is
a recovered room map.

The room jump table $6DD7/$2DD7 (handlers $704A STG2A, $7056 STG2B,
$7163 STG2C) sets room state, scroll and palette copies. The block transfers
found there copy palette blocks:
- TII $A504, $3CA0, $0060
- TII $A666, $A466, $009E
- TII $A464, $3C00, $00A0
Block transfers from $A000-$BFFF to VRAM ($0002/$0003) copy palette and
scroll data; no BAT/tile transfer was found.

Conclusion: the BAT is built by a routine not yet located (most likely the
CD room loader / object interpreter). Gameplay Mednafen F5 states remain the
reliable path; the state pipeline is available in tools/extract_state.py and
tools/pack_state_window.py.

## BAT row writer found (2026-11-11)

CDRAM `$7190` is a BAT row writer:

```
LDA ($D8),Y      ; next tile byte from the map stream
BEQ end_of_row   ; 0x00 terminates the row
...
LDA #$00; ST0 #$00; STA $0002/$0003   ; VRAM address from $D6/$D7
LDA #$02; ST0 #$02
PLA; CLC; ADC $3059                    ; base 0x00 or 0x40
STA $0002; LDA #$F7; STA $0003         ; BAT word 0xF7xx (palette 15)
INC $D6 (and #$3F)
```

`$7187` is the variant that sets base `$3059 = 0x40`; `$7190` uses base 0.
The table at CDRAM `$7100-$7186` is **45 entries of 3-byte little-endian
row offsets** (0x5C, 0x64, 0x6C, 0x84, ... 0x460); the differences are row
lengths 8..64 bytes.  This is the row table for the palette-15 background
layer.

The state's zero-page `$D8/$D9` is `0x3E00`, but that work-RAM region holds
the 8-byte sprite table (`$D8..`), not the map stream: the pointer is
overwritten after the map is built. The `+0x800` STG region is high-entropy,
but it has not been linked to a runtime BAT stream.

## Correction: $7190 is the text/menu renderer

The only caller found (`JSR $CCB1` at CDRAM 0x6C7B/0x6C7E) sets
`$D8/$D9 = 0xCCCC`, which points at the ASCII string **"PUSH RUN BUTTON"**
at CDRAM 0x6CCC.  Therefore the `$7190` row writer is the **text/menu BAT
renderer** (palette-15 tile rows), and the 45-entry 24-bit table at `$7100`
is its text/font row table, not the stage map.

The palette-15 text renderer is unrelated to terrain. The STG1A room terrain
is now recoverable from the resident initializer at `$42A3`; the equivalent
room-map path for the other STG blocks is still open.

## Full-word writer $D1E5

`$D1E5` writes 16-bit BAT words from a stream at `$D8`:

```
LDA ($D8),Y; STA $0002; INY
LDA ($D8),Y; STA $0003; INY
INC $D6; DEC $D4; BNE ...
```

No direct `JSR $D1E5` / `JMP $D1E5` caller was found, and the byte pairs
`E5 D1` in the CDRAM are instruction operands (`SBC $D1`), not pointer-table
entries. Its caller is likely reached through a RAM vector/trampoline that
has not been located.

## Correction: the `$9366` graphics decoder

The sector-1000 stage chunk contains an LZ-style decoder at logical `$9366`
(raw file `$23F956` after stripping sector headers). Its caller at `$87E9`
uploads an 8 KiB byte window to VRAM word address `$1000`; it does not write
BAT words. This is a tile-data path, not the missing terrain map generator.
See `docs/upload-routines.md` for the header and history-buffer details.

## STG1A runtime room map path (2026-12-03)

The direct 32×24 word scan above still rules out `$29F0` as a stored room BAT,
but the four STG1A maps can be reconstructed by running the resident room
initializer against the `.stg1a.mc1` state. `tools/probe_stg1a_rooms.py` calls
`$42A3` for room IDs 0–3. The first three areas return to a probe sentinel;
area 4 transfers to `$CE9E`, whose downstream purpose remains unclassified.
No disc sectors are read during these calls.

The initializer loads each eight-byte descriptor from CDRAM `$A014`, sets the
player/camera state, and runs `$5C68`. `$5C68` calls `$5E08` 17 times to expand
the BAT around the camera; `$5F2D` resolves the tile words before `$20DE`
writes VRAM. The room event handlers at `$6E27` add object types 17, 22, 19
and 20 in areas 2–3. The event argument bytes are `$91` at `$6E46` for type
17 and `$16`, `$13`, `$14` at `$6E5C` for types 22, 19 and 20. Their raw
coordinates are `(87,0D)`, `(A4,02)`, `(AA,02)` and `(AA,12)` respectively.
The handlers pass X in `$D6` and Y in `$D7`; `$5729` stores X at `$2569/$2582`
and Y at `$2537/$2550`. These are 12.4 fixed-point pixel coordinates, with
X initialized to a half-pixel (`$80` in its low byte) and Y initialized to an
integer pixel. The runtime room cameras are X=2048 pixels for area 2 and
X=2560 pixels for area 3; Y=0 in both captures.

The object templates begin at CDRAM `$A09C`, with 19 bytes per type. Type 17
uses class/state/animation/palette `50/00/2C/02`; type 22 uses
`54/08/33/00`; types 19 and 20 use `50/00/1E/05` and `50/00/1F/05`. Their
12 frame descriptors are at the `$A7E4` table targets. Sprite colors come
from CDRAM `$A464`; palette 5 matches the live save palette, while palettes 0
and 2 are absent from live CRAM because those objects are not active in the
static save.

`tools/extract_stg1a_event_objects.py` exports the frames and indexed tile
data. `tools/probe_stg1a_event_animations.py` executes the source `$67F7` and
`$67DD` routines: types 17 and 22 hold frames `$65` and `$7D`; type 19 loops
`$32/$33` at two updates per frame; type 20 loops `$34–$3B` at two updates
per frame. This verifies frame selection and animation timing, not movement,
AI, collision or damage. `tools/pack_stg1a_event_objects_md.py` assigns each
object to one of the existing four Mega Drive palette lines without changing
the room/HUD/Valis palettes. Type 19/20 retain exact colors; type 17/22 use
nearest-color remaps; those two remain candidates for palette tuning against
live gameplay.

`tools/probe_stg1a_event_objects.py` runs the room initializer, actual event
handler, and `$584D` for 16 source updates without disc reads. The state byte
at `$26E0` selects handlers through CPU table `$801C` (CDRAM offset `$401C`
under MPR4): state 0 calls `$80CC`, state 8 calls `$849E`. Type 17 stays at
`(2168,208)` pixels, type 22 at `(2632,32)`, type 19 at `(2728,32)` and type 20
at `(2728,288)`. Types 19 and 20 move on Y by `$0C` and `$06` raw 12.4 units
per update: 0.75 and 0.375 pixels. Type 17 and 22 stay in place in this
isolated object-handler trace. The complete `$42D8` dispatcher additionally
moves type 22 by `$08` raw units (0.5 pixel) per update; after 400 updates the
full-loop trace reaches Y=232 for type 22, Y=332 for type 19 and Y=438 for
type 20. The static-state replay's source SAT is empty from update 10 onward, so
these are internal object coordinates, not proof of visible live behavior. See
the corrected full-frame evidence in `stage-status.md`.

`tools/probe_stg1a_event_render.py` calls the source per-object renderer
`$5B96`, which follows `$7952/$796C` and emits SAT entries through `$D4BE`.
All source component patterns, offsets and flags match the extracted frame
descriptors. The validated screen anchors are `(120,200)` for type 17 in area
2, and `(72,24)`, `(168,24)`, `(168,280)` for types 22, 19 and 20 in area 3.
The high argument bit on type 17 flips its SAT components horizontally. The
script writes [PCE/MD 320×240 scene comparisons](../build/stg1a-review-20261203/event-objects/runtime-scenes/)
using the source room maps and Mega Drive palette resources. These direct
source-render calls do not establish full AI, combat or collision behavior.
The packer option `--emit-game-assets` writes the two event tile blobs and the
generated frame/chunk/sequence header consumed by `game/src/stage1a_state.c`.
The module draws the four observed instances through linked SAT entries and
replays their measured animation and vertical movement. Its EU/PAL build is
`build/valis3-stage1a-pal.iso`; it compiles, but has not been booted with an EU
BIOS.

The snapshots and direct room-to-Mega-Drive pack comparison are reproducible
with `tools/probe_stg1a_rooms.py`, `tools/pack_stage1a_rooms.py`, and
`tools/compare_stg1a_room_pack.py`. This recovers the four live STG1A maps,
not the raw compressed map format or the equivalent loader for the other nine
PCE blocks. The save-state pipeline remains the reliable route for those rooms.
