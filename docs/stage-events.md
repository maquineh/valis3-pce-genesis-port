# STG1A actors and room events

On TJCD0009 track 2, the stage header starts at INDEX 01-relative sector 304. Each sector has 2048 user bytes after its 16-byte Mode 1 header. In the STG1A Mednafen capture, MPR2/MPR3 are `$80/$81`, MPR5 is `$85` and MPR6 is `$83`. These select the engine overlay starting at sector 32 and CPU `$4000`, the first 8 KiB of STG1A at `$A000`, and the SAT-writing overlay starting at sector 48 and CPU `$C000`. The separate dispatch bank mapped at CPU `$8000`, MPR4 `$82`, begins at sector 44.

## Sprite and animation indices

The two branches at `$7952` read `$A7E4,Y` and `$A8E4,Y`. They implement a single table of little-endian pointers indexed by the entire eight-bit frame ID. The pointer at STG offset `0x0800` belongs to frame 14. Including the preceding 14 indices per stage yields 987 indexed frames across ten stages. The extractor preserves aliases.

The frame starts with a piece count. Each piece contains SAT attribute-high, signed Y and X offsets, and a little-endian VDC pattern word. The writer at `$D4BE` rejects a composite that exceeds the remaining sprite capacity. For mirrored actors it flips attribute bit 3 and computes X as the negative of the original offset minus the width. It copies the pattern word, sets sprite priority and writes the caller's low four palette bits. The executable test checks all indexed pieces facing both directions.

For regular stage actors, `$5A34` selects the animation sequence through a second pointer table at STG offset `0x0744`. Byte zero of each sequence gives the number of (countdown, frame) pairs. The initializer at `$5A18` starts with the **last** pair. The updater at `$59DD` leaves countdown `$FF` on hold. Actor handlers may select another sequence before it finishes.

The Sega CD module advances the initial sequences for the placed actor
templates. `tools/test_pce_actor_animation.py` executes the retail
initializer and updater and compares 200 updates of each sequence to the
native implementation. Handler 1 includes the observed approach, jump,
landing, floor collision and off-screen retirement. Other actor handlers
and their changes of sequence remain separate work.

## Camera admission

The gameplay loop calls `$55F4` before actor updates at `$584D`. The stage has four parallel byte arrays. STG offsets `0x0924`, `0x0980`, `0x09DC`, and `0x0A38` supply Y, X, flags and a mutable latch, respectively. Coordinates are in 16-pixel metatiles. The regular scanner considers records 4–59 in ascending order and allocates the first free RAM slot from 9 down to 0. Records 0–3 use the separate `$56B4` entry point. Records 60–91 have a separate consumer at `$6933` with eight available slots and a rectangular camera window.

With camera cell `(cx,cy)`, regular placements enter on the perimeter of `[cx−3,cx+19) × [cy,cy+18)`, excluding the interior `[cx−1,cx+17) × [cy+2,cy+16)`. All bounds saturate to 0–255. The upper four flag bits can suppress individual edges on other stages. All eight regular STG1A placements have those bits clear. On admission, `$56D2` marks the stage latch and records the source index. The low flag nibble selects a 19-byte template at `STG+0x009C+19*id`. The template supplies the handler index, default animation and palette; a separate code table at `$801C` resolves the handler.

| Source record | X, Y metatiles | Template | Handler ID | Initial sequence | Initial frame | Countdown |
| --- | --- | --- | --- | --- | --- | --- |
| 12, 13 | (24,43), (27,43) | 2 | 1 | `$24` | `$4B` | 8 |
| 14 | (40,42) | 3 | 2 | `$27` | `$50` | 10 |
| 15, 16 | (74,42), (83,43) | 2 | 1 | `$24` | `$4B` | 8 |
| 17 | (91,44) | 3 | 2 | `$27` | `$50` | 10 |
| 18, 19 | (97,44), (105,44) | 4 | `$F7` | `$30` | `$7A` | `$FF` |

On the row with camera Y=32, a camera advancing right first admits records 12 and 13 at X=6 and 9. Their initial anchors are (392,704) and (440,704) pixels. The secondary family has fourteen placements on this row of the world. Its source index is offset by 60 from the low-level secondary scanner's X register.

## Room transitions

The room loader at `$78D3` copies eight bytes from `STG+0x14+8*room` into `$23AA..$23B1`. The player initializer at `$473F` loads the two start cells, and initializes camera Y from the upper nibble of the player's Y. The ordinary exit at `$792B` tests equality with exit Y when the last byte is nonzero, otherwise equality with exit X. The caller checks stage flag `$20` bit 3 and the region index before this exit. Ordinary indices wrap after 3. Index 4 is a separate entry selected at `$41EF`.

| Region | Camera bounds, cells | Player start, cells | Exit field |
| --- | --- | --- | --- |
| 0 | (0,0)–(32,0) | (2,13) | X=47 |
| 1 | (128,0)–(128,0) | (130,13) | Y=23 |
| 2 | (160,0)–(160,48) | (170,4) | X=255 |
| 3 | (0,32)–(112,32) | (2,45) | Y=255 |
| 4 | (112,32)–(112,32) | (114,44) | separate entry |

STG1A script state zero also tests player X ≥15 at `$6EC5`. It sets `$2378=3`, increments the script state at `$3044` and requests a reload of the current region. The supplied stage-1A capture starts at X=15. The idle and held-right source traces both show region 0 reloading, player (2,13) at frame 3, and dialogue mode 3 at frame 6. Region 1 initializes script step 4 at `$6E46`. Region 2 initializes step 9 at `$6E5C`, creates three scripted actor slots, and eventually increments the region from step 11 at `$6FAB`. Those scripted actors and the dialogue precede the placement area in region 3.

## Reproduction

```sh
python tools/pce_stage_events.py
python tools/test_pce_stage_events.py -v
```

The extractor checks the native table against the disc and writes source offsets, IDs and the stage hash to `build/pce_parity/stg1a-events.json`. The tests execute the retail frame lookup and SAT writer. A second test builds the actual SGDK event header with a host C compiler and compares slot order, record latches as observed through repeat entries, spawn positions, initial frame state, secondary admission/retirement and the opening threshold across 117 camera samples. Use Linux/WSL with `cc` for the native comparison. These component checks use controlled camera inputs. The native header provides placement and room predicates; scripted dialogue and camera playback have separate full-disc comparisons below. Other actor-specific AI remains incomplete.

## Full-disc opening comparison

The US Sega CD BIOS and Genesis Plus GX ran the linked disc from boot. After
the target's entry at the first captured civilian dialogue, a shared
sequence of six short jump presses and walking right matched the retail Beetle
PCE trace on 208 consecutive frames. The comparison covers integer X and Y,
animation selector and frame. It does not establish enemy or attack parity.

`tools/stage1a_cd_trace.cs` is the Windows libretro capture frontend used
with the local 32-bit Genesis Plus GX DLL. The source trace is
`build/pce_parity/input/opening-walk/base-ram.bin`. With the captured target
RAM files in the specified directory, run:

```powershell
Copy-Item tools/stage1a_cd_trace.cs build/extracted/mmd_probe/WalkTrace.cs
Push-Location build/extracted/mmd_probe
& C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe /nologo /platform:x86 /out:WalkTrace.exe WalkTrace.cs
./WalkTrace.exe ../../sgdk_cd/valis3.cue parity
Pop-Location
python tools/compare_stage1a_opening.py build/pce_parity/input/opening-walk/base-ram.bin build/extracted/mmd_probe
```

This capture expects `bios_CD_U.bin` and `genesis_plus_gx_libretro.dll` in
`build/extracted/mmd_probe`. The PCE trace uses the input sequence and
state identity recorded in its `trace.json`. The initial dialogue and two
civilian messages use the source framebuffer, converted into target tiles.
The full stage and later scripted dialogues remain incomplete.

The no-sword interaction has a separate original-disc trace at
`build/pce_parity/input/civilian-dialogue`. In a full-CD replay of the same
inputs, `tools/compare_stage1a_civilian.py` compares 56 consecutive frames of
position, animation, health, invulnerability, timer and charge, including
both messages and the pause after dismissal. For all three captured dialogue
panels, the 224 by 80 pixel non-black mask matches the original; respectively
2,532 of 5,766, 2,684 of 5,210 and 2,508 of 4,959 opaque pixels differ after
quantization to three bits per channel. Those colour losses remain visible.
The replay frontend is `tools/stage1a_civilian_trace.cs`; compile it with the
same x86 compiler and run it with prefix `civil`, then run
`python tools/compare_stage1a_civilian.py build/pce_parity/input/civilian-dialogue/base-ram.bin build/extracted/mmd_probe`.

A longer walk matches the same fields for source frames 34 through 840,
including the first room transition and the start of the next room. The
following room and vertical sequence now use input-controlled recordings of
the retail script, including eleven captured dialogue pages, sprite poses and
their source positions. The recordings pause for the player's dialogue input;
they are not a general translation of the source event dispatcher. The first
room's ten pages and the vertical room's page have matching 224 by 80 non-black
pixel masks at the sampled full-page frames. The original's text reveal and
fade are not yet reproduced, and palette conversion changes many colours.

The retail capture is produced by `tools/pce_room1_oracle.py`; its state,
input times, RAM, SAT and dialogue framebuffer hashes are retained under
`build/pce_parity/input/room1-script` and `room2-script`. On the full Sega CD,
`tools/stage1a_continuous_trace.cs` replays the same dialogue inputs and then
walks, jumps and attacks from normal stage entry. Run
`python tools/compare_stage1a_continuous.py build/pce_parity/input build/extracted/mmd_probe`
after capturing with prefix `continuous`. The latest matched run covered 3,334
source frames of player state, including both scripted rooms and a combat
sequence through a fall and life reload; room 2 also compared two scripted
actor states. In combat, the same run compared active actor count and weapon
presence and position for all 801 frames, plus the first placed enemy's
position and animation for 363 frames. It does not establish parity for every
enemy or wave.

For a continuation that holds jump across the first pit, placement 14 uses
handler 2 at `$81B9` in the sector-44 bank. It emits two type-16 projectile
records through `$6140`, separated by 60 updates, then waits 180 updates.
The projectile starts 24 pixels to the actor's facing side and 37 pixels above
its anchor, moves at 1.5 pixels per update, deals two damage and retires beyond
the camera margin. Contact with this actor deals three damage. The disc table
is at player bank `$A222`; the projectile's palette and patterns were checked
against VCE/VDC RAM in `build/pce_parity/input/pit-probe/frame-0100.state.gz`.
Combat sprite patterns for these captures use STG1A offset `$A000`, not
`$E000`; the generator checks the captured VRAM bytes when that state exists.
`tools/stage1a_pit_trace.cs` starts from the full-disc opening and repeats the
source inputs through this encounter. `python tools/compare_stage1a_pit.py
build/pce_parity/input/pit-probe/base-ram.bin build/extracted/mmd_probe`
compares 501 player and projectile frames and 281 frames of the shooter's
position, animation and health. The test covers one direction and one recorded
encounter, not all placements or attack levels.

The shooter can also be damaged by the basic and charged shots. On a hit,
the source sets its ten-update hit timer and remembers the last overlapping
projectile slot at `$291F`; `$C4C6-$C4DC` prevents the same long-lived shot
from damaging it again until the shot leaves its collision box. The target
implements those behaviors for the verified character and actor types.
`tools/stage1a_shooter_attack_trace.cs` follows the full-disc sequence and
repeats the source inputs in `build/pce_parity/input/shooter-attack`.
`tools/compare_stage1a_shooter_attack.py` matches 241 frames of player and
both projectile types, including damage to the player, and 221 frames of
the shooter's position, animation and health. The original 12 health drops
to 2 in this trace; enemy defeat and rewards are not covered by it.

An extended combat-checkpoint replay matches those player fields for 791
frames, including an off-screen fall, a 128-tick fall counter, the pause,
and the first life reload. The input lock below the screen follows `$47EB`,
the fall counter begins at `$4D1A`, and `$4233` requests the reload. This
comparison does not establish game-over behavior or all enemy interactions.
The replay frontend is `tools/stage1a_long_enemy_trace.cs`; with target output
prefix `long-enemy`, run `python tools/compare_stage1a_long_enemy.py
build/pce_parity/input/vertical-advance/base-ram.bin build/extracted/mmd_probe`.

The full Sega CD also admitted placement 12 while walking from the region 3
development checkpoint. The first recorded admission was at camera pixel
`(96,512)`, corresponding to source cell `(6,32)`. This agrees with the
retail CPU admission test. A subsequent original-disc capture continued the
vertical sequence into region 3. With the same right and jump inputs, the
Sega CD matched player position, animation, health and invulnerability for 241
frames through the first contact and initial recovery. Active actor count
matched for the first 191 frames. The first enemy's integer position, sequence and frame matched
for 61 frames from admission through its approach and jump. The target uses
the type-2 hit box and the original two-point damage and knockback. In a
separate original-disc continuation, 120 frames matched player position,
animation, health, invulnerability, and basic-shot presence and position.
The first 26 frames additionally matched the first enemy's health and defeat.
This covers character 0 and the first type-2 enemy. The other attack types,
enemy behaviours, game-over handling and the rest of the stage require further work.

The basic shot's three 16×16 pieces come from captured VDC patterns
`$D800/$D900/$DA00`, matching track-2 player-bank bytes. Its source palette
6 is mapped onto the player's Sega palette line. The generator records 140
opaque source pixels whose colour changes. Enemy defeat uses the original
character-bank sequence `$25`, frames `$56–$5A`, and remaps sprite palette
10 onto the nearest available terrain line. The fixed HUD is generated from
source framebuffers, and its health, charge and time change during play. In a
matched vertical-room frame, its 256×48 non-black mask is identical; 1,666 of
1,948 opaque pixels differ after quantization to three bits per channel.
Palette conversion therefore remains a substantial visual difference.

The source trace is `build/pce_parity/input/vertical-advance/base-ram.bin`,
with its prior state and input schedule in the adjacent `trace.json`.
`tools/stage1a_enemy_trace.cs` captures the target checkpoint sequence. After
compilation with the same 32-bit compiler and directory as the opening
capture, run it with output prefix `enemy-parity`, then run
`python tools/compare_stage1a_enemy_entry.py build/pce_parity/input/vertical-advance/base-ram.bin build/extracted/mmd_probe`.

The attack continuation is `build/pce_parity/input/attack-source`.
`tools/stage1a_attack_trace.cs` captures the same target inputs. With output
prefix `attack-parity`, run
`python tools/compare_stage1a_attack.py build/pce_parity/input/attack-source/base-ram.bin build/extracted/mmd_probe`.

## Stage 1A stop checkpoint (2026-12-02)

Work stopped at the user's request. The current `build/sgdk_cd/valis3.cue`
was rebuilt from the current source after caching the actor-placement scan;
the builder reported that the boot header and all 20 ISO files match their
linked inputs, and the CUE contains 54 audio tracks. This particular build
has **not** been run in the Sega CD emulator or compared to the PCE sequence.
The placement-scan cache invalidates on camera-cell changes and actor-slot
release; its equivalence outside the existing traces remains unproved.

In the previous fully tested build, the 3,334-frame opening, scripted-room
and combat comparison matched the previously checked player, actor and
weapon fields. Source and target attack sound had normalized correlation
0.820 with 0.91 ms offset in the isolated baseline capture. Type-2 combat,
the type-3 shooter and hostile projectile have additional comparisons in
`docs/handoff-stage1a.md`. These results do not establish parity for the whole
stage. Terrain, event and actor-animation source tests passed during this
session.

The current work in `game/src/stage1a_events.h`, `stage1a_player.h`, and
`stage1a_play.h` adds source-derived hidden-item sprites, shot reveal, item
expiry, and collection of item 7 (two magic points, capped at 24). In the
retail `continuous-combat` trace, source and target matched the first item
reveal at frame 153 and collection at frame 155, including magic 0 to 2. The
subsequent build before the actor-scan optimization lost a frame around
combat frame 288 and the comparison reported 587-594 subsequent mismatches.
The latest scan optimization has not been measured, so it must not be treated
as a fix. An asynchronous audio-command experiment also reduced the isolated
sound correlation to 0.266 and was reverted; the latest build's audio has not
been remeasured. The existing `sfx-target.pcm` is from that rejected experiment.

`tools/compare_stage1a_continuous.py` now also checks magic and the first prop;
rerun `Continuous.exe ../../sgdk_cd/valis3.cue continuous` in
`build/extracted/mmd_probe`, then run the comparison against
`build/pce_parity/input`. Run the pit, shooter, attack and SFX comparisons
again after any timing change. The newly extracted item poses and their
rendering have not received visual parity validation. Item 9, other item
behaviours, magic HUD updates, pickup sound, remaining enemies and waves,
complete dialogue/room behavior, boss, exit and uninterrupted same-input
full-stage parity are still incomplete. The source uses captured scripted
room timelines, rather than a complete translated room dispatcher.
