# STG1A area 4: damage animation verification

The subsequent [PCM correction](stg1a-audio-validation.md) resolves the
target-side sound wait described below. This page retains the earlier build's
observations and absolute frame numbers for reproducibility.

The 11 December 2026 US/NTSC build fixes a VRAM allocation collision. The
action bank occupies tiles 997–1252; the item upload used tiles 1216–1228
after loading that bank. Those thirteen tiles belong to the damage poses
shown on PCE updates 348–355. The item bank now occupies 1253–1265, before
Type 2 at 1280–1443. Compile-time assertions check both boundaries and the
start of the SAT at `$B800`.

The old and corrected discs were both run in Genesis Plus GX, with the
user's US BIOS, 59.923 Hz, H40/V28 and 54 audio tracks. The correction keeps
the same source sprite patterns and palette. All 46 damage poses now match
the source player mask, SAT order and native three-bit colors, including
23,052 opaque player pixels in the captured emulator video. This is a
player-animation check, not a whole-scene or whole-stage parity claim.

## Reference and reproducible commands

The source is the project's static `states/*stg1a.mc1`, SHA-256
`e102458a5ed9241d11cfea52fc13a92b53d7a65a5982503b4b49dd70c7962614`.
It is different from the newer Mednafen `mcs` slot 1. The source trace runs
the original `$42D8` routine with RIGHT on updates 1–141, LEFT on 142–180,
then neutral through 407. Its synthetic VBlank and three skipped PSG calls
are recorded explicitly. It is not native Mednafen gameplay. The report
stores the MPR bank mapping per update, source hash, TJCD0009 track 2,
INDEX 01 sector 3365 and Mode 1 user bytes `[16,2064)`.

From the repository root, with Python 3.13, Pillow and NumPy:

```powershell
py -3.13 tools/capture_stg1a_damage_source.py --syscard C:/projetos/mednafen-1.32.1-win64/syscard3.pce --output build/pce_parity/damage-source-new
```

The target capture needs a compatible libretro core, a system directory
containing the US BIOS, a built CUE, the corresponding `build/*.mmd.elf.sym`
files, and a valid campaign BRAM. It copies the BRAM into a new output
directory, selects area 4 at `(32,208)`, resets inventory and marks the
campaign pickup at x=112 as already collected. Original BRAM remains intact.
This isolates contact from the blocking pickup audio command. It does not
validate the campaign pickup placement against the PCE.

The available Linux core can run inside the local Docker image:

```powershell
$DamageRepo = (Get-Location).Path.Replace('\', '/')
docker run --rm --network none -e PYTHONDONTWRITEBYTECODE=1 `
  -v "${DamageRepo}/tools:/port/tools:ro" -v "${DamageRepo}/game:/port/game:ro" `
  -v "${DamageRepo}/build/extracted/genesis-plus-gx/genesis_plus_gx_libretro.so:/port/gx.so:ro" `
  -v "${DamageRepo}/build/extracted/mmd_probe/bios_CD_U.bin:/bios/bios_CD_U.bin:ro" `
  -v "${DamageRepo}/build/pce_parity:/audit" -w /port megacd-build `
  python3 /port/tools/capture_stg1a_damage_target.py `
  --core /port/gx.so --system /bios --cue /audit/damage-vram-r1/damage.cue `
  --artifacts /audit/damage-vram-r1 --bram /audit/city-unaligned-r1/full-docker/scd_U.brm `
  --output /audit/damage-vram-r1/contact-new

py -3.13 tools/compare_stg1a_damage.py --source build/pce_parity/damage-source-new --target build/pce_parity/damage-vram-r1/contact-new --report build/pce_parity/damage-vram-r1/comparison-new.json
```

Every output directory for a capture must be new. The comparator saves a
report and a three-column image: source sprite, target sprite reconstructed
from live VRAM/SAT/CRAM, and actual target video. It also verifies the entire
action bank and the relocated item bank against the linked resources.
The decoder rejects an unsupported Genesis Plus GX serialization signature.
Pixel checks normalize captured RGB to native three-bit channels.

For the dash regression, repeat the target command with a new output and
`--dash`. The normal Type 2 lost its 2 HP and the player retained 24 HP.
With another new output and `--dash --enemy-hp 20`, the test changes only
the isolated emulator's enemy HP immediately before the collision and
checks the unsaturated 20→17 result. Both runs passed on the corrected ISO;
their traces are in `damage-vram-r1/{dash,dash20}`. These are target combat
regressions, not a new native PCE dash comparison.

## Observed results and remaining timing issue

Baseline `city-unaligned-r1/city.cue` reproduced 38/46 matching poses. Each
of updates 348–355 had 527 different sprite-mask/color pixels, including
404 different opaque source-player pixels in the video. All thirteen item
tiles were found overwriting the action bank. The same comparator fails on
this baseline and passes on the corrected image.

Corrected ISO: `build/pce_parity/damage-vram-r1/damage.iso`, SHA-256
`f4b15a10ecf682e5c959fe4f480b6326aecf113aa4024ae1c5377520ae26f6c3`.
Evidence: `damage-source-r2/`, `damage-baseline-r5/`, and
`damage-vram-r1/{contact-r2,comparison-r2.json,comparison-r2.png}` under
`build/pce_parity/`.

PCE contacts occurred on updates 317 and 407. The current target first sets
the hurt timer at RAM frame 2843, but its hit-sound command blocks progress:
the timer stays at 90 through frame 2846, and the resident HP changes from
24 to 22 on frame 2845. The second contact is at frame 2936, after exactly
90 enemy updates. Thus this run has 93 video frames between contacts.
The queued SAT is visible one frame after the corresponding RAM update.
Source updates 318–363 map to video frames 2848–2893; the formerly corrupt
updates 348–355 map to 2878–2885. These timings supersede the older absolute
frame numbers for this build and fixture.

The unresolved sound wait also affects collecting the area-4 pickup: with
that pickup present, 141 RIGHT input frames fail to reach the Type 2 spawn
threshold. The source oracle skips PSG and cannot establish native PCE audio
timing. Investigate the target's command wait and measure native source
gameplay before claiming continuous same-input timing parity. Other actors,
the complete STG1A route, and live PCE palette behavior remain open.
