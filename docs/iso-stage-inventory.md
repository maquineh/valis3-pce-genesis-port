# ISO stage inventory

Track 2 of the Japanese retail disc contains ten STG blocks of 40 MODE1 user-data sectors (81920 B) each. The extractor skips each raw sector header and ECC.

The header at +0x10 is the stage index, +0x11 is the room count, and +0x13 is the chapter.
Raw 4bpp tiles start at logical +0x6000 (sector 12) and use direct PCE tile IDs $100-$7FF; the first 1024 patterns match the STG1A and STG2A saves. Earlier +0x6E40 is the raw-track address for sector 12, not the logical payload offset.
Palette data is at +0x264; Shift-JIS text is at +0xC00.

| block | sector | idx | rooms | ch | tiles | save state | module |
|-------|--------|-----|-------|----|-------|------------|--------|
| STG1A | 304 | 0 | 4 | 3 | 1792 | states `…stg1a.mc1` | `STAGE1A.MMD` |
| STG2A | 344 | 1 | 3 | 4 | 1792 | root `.mc0`, states `.mc0`/`.mc1` (room 1 + seaside) | `STAGE2.MMD` + `STAGE2A2.MMD` |
| STG2B | 384 | 2 | 2 | 4 | 1792 | root `.mc2` | `STAGE2B.MMD`, `LAKE.MMD` |
| STG2C | 424 | 3 | 4 | 4 | 1792 | root `.mc3`, states `.mc2`/`.mc3` (dungeon + green room) | `STAGE2C.MMD` |
| STG3A | 464 | 4 | 3 | 5 | 1792 | root `.mc4`, states `.mc4` | `STAGE3A.MMD`, `CASTLE2.MMD`, `CASTLE3.MMD` |
| STG3B | 504 | 5 | 2 | 5 | 1792 | runtime sampling | `STAGE3B.MMD` (road and trial) |
| STG4A | 544 | 6 | 2 | 5 | 1792 | states `.mc9` | `STAGE4A.MMD`, `STAGE4A2.MMD` (alternate capture `STAGE4AX.MMD`) |
| STG4B | 584 | 7 | 3 | 5 | 1792 | runtime sampling | `STAGE4B.MMD`, `STAGE4B2.MMD`, `STAGE4B3.MMD` |
| STG4C | 624 | 8 | 3 | 5 | 1792 | runtime sampling | `STAGE4C.MMD`, `STAGE4C2.MMD`, `STAGE4C3.MMD` |
| STG5A | 664 | 9 | 4 | 6 | 1792 | runtime sampling | `TOWER.MMD` + `GALLERY.MMD` |

Tile sheets: `build/gfx/stg_inventory/<NAME>_tiles.png`; contact sheet: `build/gfx/stg_inventory/contact.png`.

The four blocks without a dedicated save use the resident initializer and the 3A capture described under T67.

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
on PAL and NTSC. The window uses a dedicated blank glyph and the display
waits for a complete first frame.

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
## T73 STG5A through route

Room order follows the four descriptors in sector 664. From CITY press
Left eight times for the first tower, four times for the first gallery,
ten times for the second tower or nine times for the last gallery.
`tools/pack_tower.py` samples ten 256px bands per shaft. The second shaft
starts at world column 34. `tools/pack_gallery.py` samples 12 and 6 screens
respectively. It derives a per-pixel height table from the ledge and slope
tile IDs and leaves 17 gaps in the long gallery. A 64-column VRAM ring
streams the foreground over a repeating rear brick wall. The second
gallery ends under the planet backdrop. The two galleries replace the
old two-screen 5A sample.

Scene IDs 25 through 28 share two executables and use inventory slots
16 through 19. The sub CPU BSS now begins at $1E800, leaving the movie
cache at $20000 unchanged. The gallery save stores world X, and CONTINUE
computes the supporting floor from the restored column.

Genesis Plus GX tests in both regions:

* `test_stage5.py` uses controller commands for the full sequence,
  checking live exits and 45 colors at peak, including the title return.
* `test_tower.py` checks 31 landings, and `--second` checks 30.
* `test_gallery.py --room 1 --resume` checks X, feet, grounding, camera,
  HP and module on return from the menu.
* `test_stage4.py` still enters the first tower from 4C.
* `test_story_frames.py` with and without `--rescue` still matches all
  482 distinct movie images and the visible subtitle bands.

### Full-frame movie checks

The movie player updates the window outside scanlines 160-223. Tracks
8, 10, 12 and 18-20 use eight pixels per text line to leave more of the
picture visible. Seven full-height cues on tracks 10 and 12 still cover
one row of art. Track 6 fades through a uniform color.

The regional checks cover 1,574 distinct picture signatures across
tracks 6-21, and 164 English cues. The image check verifies all 224
lines by comparing the lower 32 lines against valid complete overlays
for that picture. The cue checks verify text timing in the central
half of each interval. Black loading intervals are excluded. This
does not measure audio drift or prove frame timing on a physical CD drive.
Run test_story_frames.py with --skip-dense to press Start for one
frame during track 9. The clock sampler latches the press across
decompression and tile transfers until the player handles it.

## STG5A encounter with Glames

The planet gallery now ends with Glames. Sector 664 holds both the stage
and duel sprite sets. For the duel, advance the stage VRAM image by
`0x4000` bytes before following the 19 descriptors $64 through $76
at $A7E4. `tools/pack_glames.py` precalculates the flips, splits the
pieces into 128 unique 16 by 16 sprites, and skips the pickup tiles at
960. It expands the four animation sequences from $A7AC, $A7B0, $A7AE
and $A7B4 in reverse pair order, with $FF as the final hold marker.
The warning in English adapts the text near stage offset $0AA3.

`tools/test_stage5.py --spells` follows both towers and galleries.
It waits for the three attacks before fighting back, checks the
14 body poses, all four text pages, live player and zero boss HP.
The standard run attacks immediately. Both paths returned to the menu
in NTSC and PAL, peaking at 44 distinct colors per frame on build 98.

The selected palette, movement, spell trajectories, damage, attack order,
airborne enemies and placement of pickups need further source comparison.

## Acts 2 through 4

Victory saves the next playable room before launching the film. Start skips
to that room. The Japanese CD-DA has 56 timed English captions. A second build
of the same player selects the five middle chapters so the text fits in
the 8 KiB code slot. The tests verify that the caption window only covers
black pixels on each source frame and compare the glyphs in Genesis Plus
GX against the font during the middle half of every cue.

| Route | Story modules | Audio tracks | Distinct pictures | Peak colors |
| --- | --- | --- | --- | --- |
| STG2C to castle | 45 | 13 | 33 | 18 |
| Mirror trial to cemetery | 46–48 | 14–16 | 136 + 82 + 37 | 25 |
| Ice caves to tower | 49 | 17 | 78 | 30 |

Capture with `tools/capture_pce_story.py` using act2, act3 and act4 into
separate directories. Pass them to `tools/verify_story_stream.py game/res/gfx`
with `--act2-captures`, `--act3-captures` and `--act4-captures`.
Track 14 uses HScroll during the pan. In track 17, frames 274 through 388
sampled every six ticks require up to 23 nearest-color substitutions per
256×224 frame. All other samples match at DAC precision.
The boss integration, castle and stage 4 tests check the displayed images
in Genesis Plus GX and require every distinct picture before the next room.

## Act 5 ending and credits

The victory notice leads into modules 41 through 44. Start returns to the
title. The final THE END portrait stays on screen until Start.
The Japanese voices and music use
the existing Mega CD audio tracks. The three voiced scenes have 27 English
cues. Staff names and song credits remain in the captured Japanese art.

| PCE CD-DA | Mega CD | Captured frames, end exclusive | Encoded updates |
| --- | --- | --- | --- |
| 31 | 18 | 202–4633 | 142 |
| 33 | 19 | 4768–6783 | 97 |
| 35 | 20 | 6918–9203 | 169 |
| 37 | 21 | 9277–28201 | 641 |

Use `tools/capture_pce_story.py ending` with the original disc and Beetle
PCE Fast. It sets the stage index at $2308 in an in-memory copy of the
post-battle checkpoint. The resident dispatcher at $40C8 selects act 5.
Track 37 stops at frame 26695. The silent tail includes the final portrait
and THE END, unchanged from sample 27840 through 32640 in a longer run.
The capture prints four packing commands. Run
`tools/verify_story_stream.py game/res/gfx --ending-captures <capture-dir>`
to compare every six-frame sample with the packed art at Mega Drive DAC
precision. The city uses the transparent palette entry zero to carry a
0–7 pixel hardware pan. For credits, a sequence of fading colors can
share one tile index while only its CRAM value changes.

The additional files push the ISO root directory into a second sector.
The build generates a local include for the MegaDev CD reader using the
same 22-byte stride as its lookup loop. The SDK installation stays intact.
`tools/test_stage5.py --ending` checks the whole transition from the first
shaft through the title return, including image digests, subtitles and
color counts. The default route exercises Start during the first clip.

## STG4A-C streamed route

The three room tables at sectors 544, 584 and 624 span 87 screens.
The cemetery has 12 and 11 screens, the desert 12, 12 and 6, and
the ice caves 16, 8 and 10. Each room loads its own module and
streams columns into two 64-cell rings. Plane B scrolls at half speed.
The two scenery lines leave two palette lines for actors and effects.

To regenerate from the local disc extract and saved PCE state, run
`python tools/probe_phase4_floor.py` then `python tools/pack_phase4.py`.
The probe restores RAM before each eight-pixel sample. Missing sand
samples use interpolation. Extra ice shelves bridge gaps where mobile
objects were unavailable in the initializer. Pickups, scrolling ratios
and attack distances remain provisional.

STG4A reads 21 and 27 records from sector 544. The cemetery retains
eight concurrent actors across screen edges. Skulls and shots use
camera-relative Q4 coordinates to avoid overflow at pixel 2048.
Frames $29-$2C and $37-$3E use shared pattern data with per-piece
coordinates. Run `tools/test_stage4.py --source` with the disc and
checkpoint available. The two regional routes visit all 48 records,
compare 141 falling-trap updates, 24 ground animation updates and
two 150-update lightning cycles with the PC Engine dispatcher,
then enter stage 5 after the Ashura duel. Peak color count was 46.
The route does not exercise the full column collapse and recovery
or verify every contact.

STG4B streams 11, 9 and 5 regular encounters from records 12 through
37, skipping empty record 30. Each room uses eight live slots. The
packer reads HP and damage from the sector templates and shares sprite
pieces across frames $29-$4A. Tiles 448-639, 762-953 and 976-1279 leave
the player and pickup banks intact. The fighter approaches at half a
pixel per update and starts its 56-update thrust at 48 pixels. The fish
switches to $46/$47 after a 42-update leap. Check the thrust hit area
and movement on slopes
before treating the desert as complete. The source test checks record
identity and initial coordinates, not the full behavior of each actor.

On the second update of frame $30 the desert totem fires pattern 4
from 48 pixels above its base. The four projectiles share frame $31.
In Q4 their velocities start at (±18, -44) and (±29, -12). Gravity
adds one before each movement until vertical speed reaches 48.
The source test calls $6140 and $62AD and compares each arc up to
its lower exit or 72 samples with live RAM while the player stops near
the first totem. The ten shot slots are independent of the enemies.

The last STG4B page loads record 0 from the alternate bank. The
guardian has 120 HP and four points of damage. Its 496 tiles replace
the regular enemy bank at 976-1471 in 16 transfers. $23 and $24 use
48, 7 and 32 updates per pose. Patterns 11 and 10 launch 24 pixels
to the left, at foot height and 48 pixels above it respectively.
The route holds fire to observe both releases and the charge before
defeating the guardian. Attack order, charge range, arena lock and
48-update exit delay are port choices pending reference checks.
The $22 sequence is a stationary summon. Calling $9743 with record
zero in slot 9 and stepping $584D shows no vertical movement for
300 updates. $9756 attempts a spawn every 16 updates with the first
at offset 12. Slots 10-15 hold type 9 actors that flash at the base
and rise two pixels per update after a 31-update warning. Their four
poses use another 24 tiles at 448. The port initializes $7A06's
generator from the capture seed $7A16 on arena entry. The sequence
does not track unrelated random draws earlier in the stage.
The source test compares the 300 guardian poses and the six slots'
X coordinates through update 128, before the first offscreen removal.

STG4C loads records 12-47 with 19, 6 and 11 encounters per room.
The five types use sector HP, contact damage and sprite descriptors.
The patrol attacks after 120 updates. During pursuit an attack flash
can trigger the defensive animation. It blocks weapon damage for 5+64
updates, then pursues for another 30 before swinging. The flash is a
port approximation of the resident $2022 input flag. Contact uses the
same box across frames 41-48. The leaping trap bursts into
four shards. The other hazards bounce, follow rectangular paths or
stay fixed at the spike sites. The seven-pixel foot span permits a
landing on narrow ledges beside the spikes. The input planner scores
spike overlaps when selecting jump holds. The seven bouncing enemies probe two adjacent cells before moving,
using a 256-column mask packed from $5F64. With --source the test
compares their visible update sequences against $584D and checks
the guard pose, position and HP during the entire block.
The source test checks spawn coordinates and 256 airborne updates
across six leftward jumps against isolated calls to $584D. The two
slopes and the cliff use direction-specific landing times. Rightward
jumps were sampled on the source only.

Cave sprites occupy tiles 762-953 and part of 976-1471. The alternate
bank streams in over 16 blanks at the arena. On a retry the regular
bank is restored. Both sectors use the first sprite palette on MD
line 2, selected visually.

In the final cave, Ashura locks the camera on the last screen.
`tools/pack_iceboss.py` reads the alternate bank from sector 624.
Frames $45-$51 cover the 13 combat poses, $52-$55 the rotating shot,
$56-$59 the fragments and $5A the fallen pose. The six timing lists
start at $A790. All 123 unique 16x16 pieces occupy tiles 976-1467,
below the BIOS sprite table at tile 1472. The dialogue window uses
$D000 and the uppercase font starts at $D800. The six English pages
condense the original post-battle text. A, C or Start advances them.
The 36 HP, two volleys per cycle, targeting, ascent and descent speeds,
fragment trajectories and trigger position are adaptations.

In Genesis Plus GX, `test_stage4.py` uses pad input and observes X for
jump timing during CD stalls. Both regions reached module 26 after
10, 29, 23, 30, 31, 24, 32, 33 and 49, with living, grounded exits and
a peak of 46 colors over the sampled route. The test observed
30 desert poses in memory, an active ice projectile, all 13
Ashura poses, both volleys, defeat and all six dialogue pages. It holds fire
briefly so the desert fighter can complete its thrust. Separate regional tests
cover the handoff from 3B (`test_late.py --exit`) and the four rooms
from the first tower (`test_stage5.py`).

## STG3A ice castle

Sector 464 supplies three rooms of 3840, 4096 and 256 pixels.
`tools/probe_phase3_floor.py` samples the two horizontal rooms at
8px intervals. `tools/pack_castle.py` also loads the gate using the
longer initializer allowance. The eight moving platforms use frame $28
and tables $A03C through $A09B. Two move in the first corridor, four
in the second and two in the bell chamber. The player can land from
above and ride them. The 24-update jump hold is a traversal adaptation. The waterline
in the third room uses the spawn height. The two corridors scroll
the distant mountain strip at half speed. The subsequent STG3B implementation is described below.

The two corridors read 18 and 28 spawn positions from sector 464.
The $56E8 loader uses tables $A924, $A980 and $A9DC. The port sorts the
records by X, tracks defeated actors by record and supports eight active
slots. The leaper uses $2D-$34, guards $36-$3A, archers $3D-$3F,
arrows $40-$43 and winged enemies $44-$46. The player uses the captured
3A poses. Trigger distances, HP, pickups, the single simultaneous arrow
and water collision remain adaptations.

Run `tools/probe_castle_actors.py` with the PCE checkpoint to inspect
individual $584D updates. `tools/test_castle.py --source` compares the
observed leap poses and vertical offsets for 54 updates, 128 vertical
flight offsets and 32 arrow poses and heights with those measurements.
These are isolated object comparisons, not a synchronized gameplay replay.

The flooded gate loads templates 8 and 9 from the first two records of
the $56B4 spawn routine. The bell uses frames $47-$4E in the alternate
bank and sequence $A798. The closed door uses $4F. The handler at $9102
sets thresholds of 15, 20, 20 with a 90-update pause on each ring.
Jump and strike the bell until Justice, Truth and Courage have sounded.
The encounter adapts jump height, sword damage, hit range, reinforcement
positions and the existing magic sound. The source routine at $729D
requests reinforcements every 180 updates.

`tools/test_castle.py` starts five Right presses from CITY. The
regional pad tests recorded 5 -> 34 -> 35 -> 22, including rides on five
platforms and a live exit after all three rings. The pad route from
`tools/castle_route.py` uses the room clock so CD stalls do not advance
the planned inputs. The source check compares platform positions
with the PC Engine routine at $53F1 from reset in each room.
Both observed 19 enemy poses and 44 colors at peak. Separate
tests still cover the current 3B window into 4A and all eight rooms
of stage 4. These runs do not establish a full campaign playthrough.

## STG3B road and trial

Run `tools/probe_phase3b.py` then `tools/pack_road.py` with the local
disc extract, the STG3A capture and the generated castle actors available.
The first initializer window covers 15 by 8 pages. The second covers
one by two. Only the occupied diagonal band needs to stream into the
64-row rings. The forward camera spans 3584 pixels horizontally and
tracks the climb from world Y 2000 to 448. Sampled PCE drops and
the bridge art agree on a 1:2 rise between X 336 and 3440. The distant
cloud layer scrolls at half speed. The sky darkens as the stars appear.

The nine English cards condense the statue, justice, truth and courage
passages near logical +0xAA0 of sector 504, using the Yuko responses.
The sentry uses frames $35-$39. The statue and apparitions use $3A-$3C.
The trial loads 156 extra tiles over the unused bridge actors at 576.
All mirror poses $29-$34 use their own descriptors. The rotation follows
the 26 updates at $A774, followed by three repeats of the four-update
flash at $A778. The number of flashes, teleport and volley timing, HP,
guardian locations, sky ramp and staircase support remain approximations. The
source encounter script and other playable character variants still
need verification.

In Genesis Plus GX, `test_late.py --exit` traverses all 449 eight-pixel
camera positions, checks white lettering in the dialogue window, verifies
180 NTSC or 150 PAL updates per card and checks the trial's 12-to-0 HP
change. `test_castle.py` now drives the uninterrupted route from the
start of 3A through 3B to 4A (5 -> 34 -> 35 -> 22 -> 36 -> 46 -> 47 -> 48 -> 10).
Both regions peaked at 41 colors in the tested route.

## STG2B forest and lake

Run `tools/probe_phase2.py`, `tools/probe_phase2_floor.py` and
`tools/pack_forest.py` with the local disc and the captured stage 3A
state. The first probe also records all nine STG2 room maps. The
second samples the floor of the forest, pier and both coast heights.
The forest spans 3072 pixels, with one height per eight pixels. The
lake spans 2560 pixels. Plane B scrolls at half speed in both.

From CITY press Right three times, then Start. Advance the ferryman's
English dialogue with A and select Yuko or Cham with Left or Right.
Confirm with A. On the lake, the boat advances automatically. Left
and Right move on deck, B jumps and A attacks. Cham uses the existing
party poses and whip. Stage 2C still returns to Yuko. The English
text condenses the disc passage near STG2B +0xAA0. The forest loads the 22 records
at indices 12 through 33. It uses eight slots with the HP values
from templates 3 through 6. The stationary objects alternate $3F/$40.
The two flyers use $36-$38 with a 30-update launch delay and different
speeds. Class $11 retains the launch vector. Class $12 turns when
the delay ends and every 30 updates thereafter. Both use the seven
slope thresholds at $7B05, including saturation at 128 vertical pixels.
The pad route compares 46 aim decisions across all 14 flyers against
the $880D and $8844 handlers, given the same relative positions.
The ground enemy uses $3A-$3C and switches to $3D/$3E on damage.
The source check compares the animation cycles and the first 32
vertical offsets of that jump with isolated calls to $584D.

The forest loader uses the two edge bands at $55F4 and the outer
bounds at $5BF7. Flyers wait for the horizontal trigger before
becoming visible. Defeats consume the record until reset. A resumed
room also loads visible records once. The first 8px of slopes at
512, 768, 1024 and 2304 use half-pixel slopes measured with the
PCE floor sampler to avoid blocking travel across the page edge.

Run `tools/test_forest.py --backtrack --source` with the usual
emulator arguments. The route reverses at x=928, returns to x=320,
then continues to the ferry. Both regions passed without a forest
death. All 44 observed loads matched eligible source columns, and
63 aiming decisions matched the source handlers.

The lake reads seven type 7 positions
and HP from sector 384. Each leap uses poses $4A through $4F.
The 80px lead before a jump, contact damage,
ground following, checkpoint initialization,
ferry speed and choice presentation remain adaptations. Rope and water effects still need reference verification.

`tools/test_forest.py` drives the forest and ferry with pad input
through to module 6. Test again with `--cham` for the second choice.
`--resume` saves mid-crossing and checks the boat position, HP and
passenger on CONTINUE. All four combinations passed on both regional
builds. The crossing tests peaked at 42 colors.
Use `--source` to check all 48 visible leap updates against the
$56D2 loader and $584D dispatcher. With `--keep`, both passengers
reached STG3A via the tower and movie 13 on both regional builds.
These longer runs peaked at 44 colors for Yuko and 46 for Cham.

## STG2C tower and crystal garden

Run `tools/pack_keep.py` with the sector 424 maps. The shaft loads
26 spawn records and the garden loads two. The ascent to the rooftop
uses the lift without the previous placeholder enemies. The port
reserves eight actor slots and six simultaneous projectiles.

The stationary attacker waits 240 updates before opening. Four seeds
leave on update 248 (zero-based), in opposite pairs with horizontal
speeds of 1 and 1.5 pixels per update. The walking guard responds to
damage with a pursuit and a close-range strike. The third enemy waits
for the player before advancing and uses an extended melee pose.

`tools/test_forest.py --keep --source` exercises all 28 records and
16 actor poses. It compares 287, 56 and 158 cycle positions with the
three isolated PC Engine handlers and checks the first 22 offsets
of all four seeds. The isolated tests do not cover later terrain
impacts, patrol turns, every attack branch or weapon reach.
These remain adaptations, as do the room activation margins.

Sector 424 supplies separate contact and target rectangles from
template offsets 4 through 11. Player contact has a horizontal half-width of 3. Standing uses a
center 24 pixels above the feet with a half-height of 22. Low posture
uses 16 and 14, sliding uses 8 and 8. The source test probes each
contact edge and one pixel beyond it via $C23C, with the sound
driver stubbed in the isolated emulator. It also compares the packed
target fields to the loaded actor. Projectiles and enemies deal 2 to
4 HP to Yuko and 3 to 5 HP to Cham. The regional pad tests observed
all three amounts per character and a 90-update recovery counter.
The slide inflicts 3 damage via the contact rectangle and uses a
10-update enemy hit timer. The port still limits each enemy to one
hit per slide. The close guard strike starts within 20 horizontal pixels after
damage. The $8B5A check on update 7 uses a larger window centered
16 pixels forward and 16 above the feet. The test checks the edges
in both directions on the source and compares all 40 pose updates
during traversal. Player knockback remains an adaptation.

At $8C56 the long-range guard emits effect 5 two updates into frame
$3C. The shot starts 48 pixels forward and 33 above the feet. It
moves 1.5 pixels per update using frames $3E and $3F. The route
checks the first 48 positions against $6140 and $62AD. The isolated
reference advances in open space. It does not test terrain clipping.
