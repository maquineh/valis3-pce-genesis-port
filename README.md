# Valis III · PC Engine CD to Sega CD

The reference is the Japanese PC Engine CD-ROM² release of Valis III (TJCD0009). The Sega CD target uses SGDK on the main 68000 and megadev for the CD boot and sub-CPU. The first module provides a partial Stage 1A gameplay build followed by the terrain and sprite viewer. Complete stage progression, combat interactions, enemies, bosses, pickups and game-wide audio parity are still under development.

## Disc-verified terrain

The extractor reads the 2048 user bytes of each raw Mode 1 sector. All ten STG blocks contain their world layouts. The original HuC6280 row renderer looks up a screen in a 16×16 grid, reads a 16×16 page of metatile IDs, then transfers four background tile words for each metatile. Together the ten stages reference 309 pages of 256×256 pixels. Each stage also supplies a 256-entry property table used by the game's collision lookup.

The executable oracle runs the original row and collision lookup code from track 2 across every occupied page of every stage. Eleven Mednafen states across six stages provide an independent check of 11,976 terrain words at the camera positions recorded in work RAM. STG3B, STG4B, STG4C and STG5A have disc and executable evidence. A gameplay capture from each is still needed for an independent visual comparison.

Each stage supplies a sprite frame table at byte offset `0x07E4`. The retail frame dispatcher resolves all 987 indices across the ten stages, including aliases. The retail SAT writer reproduces the sprite words for every indexed piece facing both directions. The [stage event notes](docs/stage-events.md) describe the camera-triggered actor and secondary placements recovered for STG1A. The four distinct graphics banks still need independent character identification.

## Reproduce the map extraction

Run from the project root with Python 3.

```powershell
python tools/pce_stage_tables.py --scene-dir build/sgdk_scenes --check-states
python tools/test_pce_terrain.py
```

The first command writes the source image hash, stage hashes, raw PCE tile words and properties, frame offsets, capture hashes and comparison counts to `build/pce_parity/stages.json`. It also writes a compact SGDK map for each stage. The default input is the local single-image CUE/ISO. For a per-track BIN, pass `--track PATH --index01 N` with the INDEX 01 position in that file, measured in sectors. Source coordinates are defined in `tools/rom_provenance.py`. See [the stage decoder notes](docs/terrain-decoder.md) for the address spaces and render limits.

## Build the Sega CD viewer

```powershell
./tools/build_megacd.ps1 -Sgdk C:/projetos/tools/sgdk
```

The build uses the local SGDK toolkit and the megadev Docker toolchain. When the toolchain and extracted audio are available, the output entry point is `build/sgdk_cd/valis3.cue`. Stage 1A starts at the first captured civilian dialogue; B advances its text. The D-pad moves the character, B jumps, C shows the civilian's messages or attacks when armed, and Start advances to the viewer. A+Start enters a development checkpoint in the later combat area. In the viewer, the D-pad moves the camera, Start or C advances to the next scene and A returns to the previous one.

The full-disc Sega CD replay matched 3,334 sampled PC Engine frames through the scripted rooms and an initial combat sequence, including measured player state, the first enemy, weapon position and actor occupancy. Later enemies, the rest of the stage and sound effects remain incomplete. The capture procedure and evidence boundaries are in [the stage event notes](docs/stage-events.md).

The older image in `dist/`, the historical seven-room megadev viewer and the exploratory notes in `docs/` predate the SGDK target and the terrain decoder. Their source-address hypotheses and placeholder sprites should be checked against the current extractors before reuse.

## Continuing development

The project skill in `.agents/skills/valis-pce-port/` covers source verification and context handoff. Its checker reads the current chat's latest usage event. At 60% it directs ongoing work to a fresh local chat with a checkpoint and verification commands.
