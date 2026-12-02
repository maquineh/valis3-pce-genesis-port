# Stage 1A continuation checkpoint

The user requests a complete playable Valis III PCE CD to Sega CD Stage 1A,
with original-disc behavior, source-traceable graphics and audio, and the same
deterministic input sequence verified on original PCE and full Sega CD. Work in
the existing checkout, preserve all assets and save states, do not commit or
push. Use `.agents/skills/valis-pce-port/SKILL.md`, including its 60% context
handoff rule. This checkpoint was written after repeated attempts to create a
successor chat hung without producing a new chat in the project listing.

The implementation is **not complete**. `README.md`, `docs/stage-events.md`,
`docs/terrain-decoder.md`, and `docs/av-oracle.md` document current evidence.
Do not infer a full stage pass from the partial test results. Source is retail
TJCD0009 track 2, Mode 1/2352, 2048 payload bytes per sector. Source addresses
are recorded in `tools/rom_provenance.py`. The working tree contains extensive
pre-existing and new changes; inspect rather than reset it.

Current output is `build/sgdk_cd/valis3.cue`, full Sega CD boot tested with
`Sega CD BIOS/RetroArch naming/BIOS_CD_U.BIN` and the 32-bit Genesis Plus GX
core in `build/extracted/mmd_probe`. ISO SHA-256 after the latest build:
`7ace15c52ff8ef8fb5fbc546c61a4b29ea91b571c9c61d3d01c9c7f5e490a4e3`.
The build checks 20 ISO inputs byte-for-byte; the CUE carries 54 retail CDDA
tracks. Rebuild after edits with:

```powershell
python tools/pack_stage1a_play.py
python tools/pack_stage1a_sfx.py
python tools/build_sgdk_cd.py C:/projetos/tools/sgdk megacd-build
python tools/mcd_make_disc.py build/sgdk_cd/valis3.iso build/sgdk_cd/valis3 --audio-dir build/sgdk_cd/valis3_audio
```

`tools/build_megacd.ps1` is the full reproducible pipeline, regenerating
original-disc captures as needed. `dist/` and `verify_all.py` describe the
older viewer, not this build. Docker image is `megacd-build`; source oracle
uses WSL and the local Beetle PCE core. `tools/build_sgdk_cd.sh` also copies
the current symbol-bearing `build/sgdk_cd/stage1a.elf` for diagnostics.

Normal entry now runs the initial civilian messages, two scripted rooms and
their eleven dialogue pages, then arms the player and enters the combat room.
Scripted room behavior is generated from input-controlled original executions
and pauses for user input; it is recorded playback, not a general translation
of the original dispatcher. Real retail sprites, palettes and terrain are
used, with documented palette losses. Source reveals and fades are incomplete.
The first type-2 enemy has verified movement, jumping, terrain and retirement;
the first type-3 shooter fires source-pattern projectiles, inflicts contact
and projectile damage, and can be hit by basic/charged shots. A fall/life
reload works for the measured sequences. Game-over and continue are not yet
implemented. Most other interactions, pickups, later waves, boss and stage
exit remain unimplemented. Enemy projectile and basic shot rendering use
native Mega Drive patterns derived from retail VRAM/disc data.

The first character's basic attack effect is the only implemented SFX. An
original PCE input-controlled capture with CDDA muted and a silent control is
converted by `tools/pack_stage1a_sfx.py` to Sega CD PCM; the sub CPU preloads
it and the PCM chip plays it while CDDA continues. A paired full-CD capture
gave normalized waveform correlation 0.820, offset 0.91 ms, gain 1.00 versus
source, with mono/11,025 Hz/8-bit losses. Other effect IDs, audio transitions,
and full native music/SFX parity remain work. See `docs/av-oracle.md`.

Latest verified traces before the SFX-only gain change:

* `python tools/compare_stage1a_continuous.py build/pce_parity/input build/extracted/mmd_probe`: 3,334 compared source frames match player state, scripted actors, combat actor occupancy, first enemy position/animation, and weapon position, including a fall and reload. Run `tools/stage1a_continuous_trace.cs` compiled x86 to refresh prefix `continuous` on the full CUE.
* `python tools/compare_stage1a_pit.py build/pce_parity/input/pit-probe/base-ram.bin build/extracted/mmd_probe`: 501 player and hostile-projectile frames and 281 shooter frames match; this crosses the first pit. Compile `tools/stage1a_pit_trace.cs` x86 and run prefix `pit-target`.
* `python tools/compare_stage1a_shooter_attack.py build/pce_parity/input/shooter-attack/base-ram.bin build/extracted/mmd_probe`: 241 player and both projectile-type frames and 221 shooter health/position/animation frames match, including repeated damage and source `$291F` hit suppression. Compile `tools/stage1a_shooter_attack_trace.cs` x86 and run prefix `shooter-attack`.
* `python tools/compare_stage1a_attack.py build/pce_parity/input/attack-source/base-ram.bin build/extracted/mmd_probe`: 120 player/weapon frames and 26 first-enemy health/defeat frames matched at a development checkpoint. `tools/stage1a_attack_trace.cs` is the frontend.
* `python tools/compare_stage1a_sfx.py build/pce_parity/input/sfx-attack/audio.wav build/extracted/mmd_probe/sfx-baseline.pcm build/extracted/mmd_probe/sfx-target.pcm`: full-CD paired audio result above. Compile `tools/stage1a_sfx_trace.cs` x86; run once with prefix `sfx-baseline` and once with prefix `sfx-target attack`.

Compile C# harnesses in `build/extracted/mmd_probe` using
`C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe /nologo /platform:x86 /out:NAME.exe NAME.cs`, then execute the CUE with the indicated prefix. Run new full-CD traces on the current build before reporting them as current. `python tools/pce_player_control.py` passed 787 controlled original-CPU player updates; `python tools/test_pce_stage_events.py`, `python tools/test_pce_actor_animation.py`, and `python tools/test_pce_terrain.py` passed. `python tools/pce_stage_tables.py --scene-dir build/sgdk_scenes --check-states` verifies 11,976 BAT words across eleven original states and all 309 extracted pages.

Next: extend the source and target input sequence across the remaining pits,
implement remaining enemies, props and pickups, damage/death/rewards, boss,
stage transitions, sound effects and real audio/visual parity, then compare a
complete uninterrupted Stage 1A. Exploratory source captures are
`build/pce_parity/input/{second-pit-probe,third-pit-probe,fourth-pit-probe}`;
they show repeated pits and spawn record 15, but the sampled scripts fell into
later pits and are not a completed route. Determine actual source behavior
from code and controlled captures before adding IDs or timings. Preserve
68000 byte-safe accesses for fixed-point X; odd word accesses have caused
reproducible address-error freezes. Secondary prop scanning is currently
cached by camera cell because interactions are not yet implemented; revise
its invalidation when implementing them. Continue working autonomously.
