# Stages 2–5 and story playback

## Scope

Gameplay revision `4ab4dca` was built for US/NTSC and PAL and exercised with
Genesis Plus GX. Controller scripts start at menu checkpoints and follow the
exits into the next section. Each run uses the matching ELF symbols to
observe RAM. The scripts compare selected movements with isolated PC Engine
routines using local disc data and a checkpoint. Each color peak below is
the maximum number of distinct RGB565 values in a captured frame.

| Route | Test and options | NTSC peak | PAL peak |
|---|---|---:|---:|
| Coast and waterfall to forest | `test_waterfall.py --source --plants --storm` | 56 | 56 |
| Forest and lake through keep, boss and Act 2 to ice castle | `test_forest.py --source --keep` with `--cham` on PAL | 44 | 46 |
| Ice castle, road and trial through Act 3 to cemetery | `test_castle.py --source` | 44 | 44 |
| Eight cemetery, desert and ice rooms through Ashura and Act 4 to tower | `test_stage4.py --source` | 46 | 46 |
| Two towers, two galleries and Glames with all three spells | `test_stage5.py --source --spells` | 44 | 44 |
| Tower entrance through complete ending and return to title | `test_stage5.py --ending` | 44 | 44 |

The coast scrolls the upper background at one quarter of the camera speed.
The waterfall combines half-speed vertical scrolling with water movement.
Horizontal corridors, the road and galleries scroll the rear plane at half
speed. The final towers halve vertical motion on the rear plane. The
gallery test also checks the movement of brick courses in rendered frames.
These ratios describe the implementation. Only sampled scenes have direct
visual comparisons.

The road mirrors track the player before the trial. In the trial, the game
checks for an open slot after 180 updates. Two guards can be active. Each
defeat effect occupies its slot for 23 updates, with five poses lasting
3, 5, 5, 5 and 5 updates. The sixteenth completed effect releases the
camera for the ascent. Use `test_castle.py --observe-trial` to compare
two uninterrupted walk and attack cycles against the PCE dispatcher.

## Story checks

| Tracks | Image checks | English cues | Test |
|---|---:|---:|---|
| 6–11 | 386 | 62 | `test_story_frames.py` and `test_story_subtitles.py` |
| 12 | 96 | 19 | Both story tests with `--rescue` |
| 13 | 33 | 17 | Forest and keep route |
| 14–16 | 255 | 25 | Castle and trial route |
| 17 | 78 | 14 | Stage 4 route |
| 18–21 | 726 | 27 | Stage 5 ending route |

Each region covered 1,574 distinct images counted per track and 164 cues.
The reference decoder reads the packaged video and compares it to the
emulator output. `test_story_frames.py --skip-dense` checks a one-frame
Start press during decoding. Seven cues on tracks 10 and 12 use the bottom
eight pixels of full-height artwork. Other cues use the clear band or a
solid fade. The tests check rendering and cue timing against the packaged
material. They do not certify the translation or original disc timing.

## Reproduction

Run from the repository root with Python, NumPy, Pillow, the Genesis Plus GX
libretro core, a matching BIOS directory, a built disc with its audio files
and the same build's ELF symbols. Source checks also use local PCE data,
including `build/extracted/data/track_02.bin`, the System Card and
`states/stg3a_additional.mc4`. Keep those files local.

For example, set the paths in PowerShell and use the same argument list
for each test above, changing the output directory for every run.

```powershell
$common = @('--core', $core, '--system', $biosDirectory,
            '--cue', $cue, '--artifacts', $gameDirectory)
python tools/test_castle.py @common --source --output build/check-castle-us
if ($LASTEXITCODE -ne 0) { throw 'Castle check failed' }
```

For PAL, change the BIOS, cue and game directory together, rebuild
`$common` and append `--pal`. The game directory must contain
`build/stage3b.mmd.elf.sym` for the castle test. Run Python with
assertions enabled.

## Limits

The runs cover consecutive sections using separate starts. A single
uninterrupted playthrough with one inventory and physical Mega CD hardware
remain unverified. The 61-color checks cover the exercised frames. The
HUD, simplified collision surfaces and room-local random streams can differ
from the original. For example, seven stage 4 stars were moved clear of
solid ledges. The two `test_stage4.py --collect` modes, `ledges` and
`ice`, cover their collection.
