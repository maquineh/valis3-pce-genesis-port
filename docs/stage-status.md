# Campanha do Mega CD

A [validação das fases 2 a 5](campaign-validation.md) cobre os testes em NTSC e PAL até o encerramento. As anotações abaixo registram versões anteriores.

### Registro anterior — NTSC: área 4 e passagem para STG2A — 5 de dezembro de 2026

O alvo confirmado é US/NTSC a 60 Hz. STG1A usa H40/V28, 320×224 ativos, 40×28 células e um update PCE por VBlank. V30/240 linhas permanece exclusivo do perfil PAL. O build `build/valis3-stg1a-us-ntsc-20261205.iso` mede 3.346.432 bytes (SHA-256 `1d84137bc79a32fd9f8b827c26fec6548ff5d5669b419dc91df504e045c7b5e1`). A recaptura confirmatória usa a BIOS v1.00 fornecida pelo usuário em `build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us/bios_CD_U.bin` (SHA-256 `779B09A46C25AE2B1493E0EC7E1AAF4B5963AA2E13B3AA1378B2CE5CCCCCA2E9`).

A recaptura confirmatória em Genesis Plus GX cobriu a rota até STG2A: 4.071 quadros a 59,923 Hz. Com a BIOS v1.00, a área 4 repetiu os 237 updates PCE com posição e quadro alinhados. No recorte compartilhado 256×224, cenário e jogador coincidiram em 13.308.237/13.308.237 pixels após quantização RGB; o Type 2 alinhou a SAT em 97/97 quadros ativos e seus 25.562 pixels coincidiram após a remapagem de CRAM. A área ficou em 320×224/H40; o maior quadro observado usou 47 valores distintos de CRAM (46 não nulos) e 32 cores RGB visíveis.

O trace usado para comparar STG1A continua vindo do save estático PCE, com entradas sintéticas; não é uma gravação de gameplay PCE. Os sete saves Mednafen fornecidos são das fases STG2A, STG2C, STG3A e STG4A. O usuário confirmou que são os únicos e que não há um save de gameplay STG1A.

O traçador executou o loop PCE `$42D8` com entradas neutras e VBlank sintético a partir do save estático: 334 updates da área 2 (incluindo a aparição de Type 18 no update 216), 1.027 da área 3 e 237 da área 4. A CRAM permaneceu idêntica nas 334 snapshots da área 2, nas 35 amostras da área 3 (incluindo updates 607–609 e 1026–1027) e nas 237 da área 4. Isso confirma somente o comportamento desse replay sintético; a paleta usada durante gameplay PCE continua sem captura ao vivo. Relatórios JSON e snapshots `.cram` estão em `build/stg1a-area4-full-20261205/ntsc-audit/pce-source-area2-ntsc-r1.json`, `pce-source-area2-cram-ntsc-r1`, e os equivalentes `area3` e `area4`.

Slots extraídos do diretório informado: `mc0`/`mc1` = STG2A, `mc2` = STG2C,
`mc3`/`mc9` = STG4A, `mc4`/`mc5` = STG3A. O campo de fase em CDRAM `$A000`
confirmou esses rótulos nos sete estados gzip `MDFNSVST`.

Captura de referência anterior: `build/stg1a-room1-walk-eu-pal-r3.iso`, 3.344.384 bytes, SHA-256 `f27b2ab526df1a36891f4ddf14ce555bacad056aabd2b594fd238257cee7660d`. Está em `build/stg1a-area3-entry-eu-pal-r3-full-20261205`: 1.073 quadros, PAL 2378–3450; o primeiro quadro completo da área 3 é o 2573, o update PCE 1027 aparece primeiro no PAL 3429 e o PAL 3450 já está na área 4.

A comparação usa o trace PCE japonês `build/stg1a-room2-replay-20261204/pce-script-vram-trace.json`, derivado de um save estático, não de gameplay nativo. O pareamento usa a SAT da iteração PAL anterior e respeita os avanços de um ou dois updates PCE.

| Ator | Resultado em 854 pares | Observação |
|---|---:|---|
| Type 22 | 854 posições iguais; 794 com a peça visível | Base atual 1112 |
| Type 19 | 785 envelopes iguais; 1 ausência na troca do update 608 | 62 diferenças restantes são dimensões de caixas: linhas transparentes do SAT PCE e caixas MD 32×32 em torno de partes PCE 16×16 |
| Type 20 | 413/413 poses visíveis alinhadas; 441 ausentes nos dois lados | Nenhuma ausência extra no MD |

As caixas de Type 19 não indicam deslocamento sistemático. As amostras de pixels de Type 19/20 têm melhor correspondência no offset (0,0). Não alterei coordenadas nesta auditoria. O CSV quadro a quadro e o resumo JSON estão na pasta da captura r3.

O handoff STG1A → STG2A foi recapturado em NTSC com a BIOS v1.00: tela preta no quadro 3903, troca de módulo no 3922 e primeira imagem de STG2A no 3982. O contato parado, dash, PCE II rápido/carregado, PCE II virado para o lado oposto, controle sem ataque e magia passaram em NTSC; testes diagnósticos confirmaram 3 de dano no dash e PCE II carregado e 2 no PCE II rápido. A captura pós-dano NTSC agora cobre o primeiro contato, a animação de 46 updates, o restante dos 90 ticks e o segundo contato no update PCE 407. A animação foi integrada e recompilada; o ajuste fino da comparação de pixels/offsets das novas poses segue aberto. Permanecem abertas VCE ao vivo e atores fora da rota observada. Não há save Mednafen de gameplay STG1A entre os arquivos fornecidos. Fechar essas lacunas antes da revisão final da STG1A e seguir depois a ordem original das fases PCE.

The target is the PC Engine CD game running on Sega CD. Keep three things
separate when reading this status:

- `STAGE1.MMD` is the current playable CITY route. Its city art and gameplay
  come from the Japanese Genesis cartridge, paired with the PCE prologue and
  rescue. It is not a port of the PCE's first `STG` stage.
- PCE Stage 1 is `STG1A` (track-2 sector 304, four areas). Its
  `STAGE1A.MMD` loads all four maps reconstructed by the PCE room initializer
  and streams a 104×30-cell first-area map through a 64-column VDP ring. A
  200×30 map for area 3 now has a 23-state script recovered from the original
  `$42D8` outer loop: it advances into area 4 after 1,027 source updates. The
  source trace keeps `$21` bit 2 set throughout, so player physics stays gated;
  the port reproduces this observed interval as an auto-script. No interactive
  area-3 segment appears in that trace. The auto-script now also replays the
  source SAT positions and frames for Type 19/20/22 through update 1027 using
  a 1,028-row table. Its late animation assets stay within the 64-color CRAM;
  Type 19 frames 50/51 and Type 20 frame 52 are preloaded into room-2 map-free
  VDP ranges, while later frames stream through tile IDs 1109–1520. The PAL
  capture matches the actors from update 609 onward. The double-buffer build
  switches the room-2 map and palette at update 608; the remaining runtime pixel
  residual still needs attribution. Area 4 loads its 53×30 streamed
  map and uses source-measured floor, movement, wall and camera limits. PAL
  H40/V30 targets 320×240 (40×30 cells); the static PCE crop begins at BAT row 7. The atlas has 644
  room/HUD tile variants, 192 player tiles and one blank tile: 837 of 2,048 VDP slots.
  Area 2 adds 960 event tiles at IDs 837–1796: 528 for Type 17's initial and
  timed animation frames, and 432 for Type 16. Area 3's auto-script uses 112
  map tiles at 837–948 and 160 sprite tiles at 949–1108. Area 4 loads 140
  action tiles at 1055–1194 and 164 Type 2 tiles at 1280–1443. The enemy uses
  two or three overlaid 32×24/32×32 sprites per frame. These are
  area-specific VRAM allocations that reuse tile IDs. Area 2 reaches tile
  ID 1,796 and overlaps live VDP tables, as detailed below. The earlier
  separate 398-tile area-3 event extraction
  remains an offline analysis asset; the current actor replay uses its own
  runtime assets.
  Background/HUD use palette lines 0–2; Valis and selected sprites use line 3,
  within the 64-color CRAM. Type 2 uses transparent overlays across existing
  palette lines 0–2 and changes no room colors. The four static room maps and
  extracted HUD BAT fragments compare exactly against PCE; a PAL capture at
  source update 384 now confirms the HUD is shown there. The first-area
  33-frame, area-3 81-frame and area-4 8-frame
  sweeps compare 6,995,968 overlapping pixels with zero color differences
  (world columns 0–95, 0–191 and 0–44 respectively).
  The area-3 software comparison matches all 1,027 background/HUD frames and
  ten intro sprite patches over 58,892,288 overlapping pixels. It does not
  include the later Type 19/20/22 event replay.
  Measured PCE acceleration, friction, variable jump, gravity, floor support,
  camera and the first two area exits now drive the player module; US/NTSC uses
  one source update per VBlank, while PAL uses a 6:5 accumulator. Area 4 movement/collision
  is also implemented. The target replays the area-3 script into area 4, but
  area 3 is not interactive. The area-4 exit is now wired to the STG2A module
  using the measured PCE trigger and delay; the runtime handoff and Continue
  passed on emulated European Mega CD. Area 4 uses a 140-tile action pack for two
  source-timed sequences: the 23-update PCE II action and an independent
  32-update RUN+DOWN dash. Mega Drive A/C trigger the first; Start+Down
  triggers the second after `$2390` reaches 43. The dash advances 2 pixels per
  PCE update while `$2398` counts down. Both fit in area 4's 64-color CRAM and
  have a 99.80%-exact software comparison across 55 frames. The regenerated
  pack uses saved VCE colors for sprite palettes 5 and 6 and uses the source
  CDRAM sprite palette 8 at `$A564` for `pattern962`. The raw retail palette
  block matches all nontransparent colors in Type 2 palette 0 and every color
  in palette 8; the static-save VCE itself is zero for both. Area 4's Type 2
  contact and dash damage pass PAL tests. Its five source frames and an
  approach/flight path are packed in 164 tiles; the
  software comparison is 25.32% exact under the stored sprite-color table.
  The source palette values are known from the retail asset, although the live
  PCE VCE transfer is not captured. The previous EU/PAL build ran at 49.701 fps
  with 320×240 active pixels. PAL runtime tests passed standing
  contact, dash, fast and charged PCE II, fire spell, and the Type 2 visual
  appearing in the frame-79
  pose. Against a 20-HP diagnostic enemy, the dash deals 3 damage; the live
  target has 2 HP. The earlier PAL route reached STG2A and cold Continue
  restored both the checkpoint and a saved non-spawn position. The fresh NTSC
  capture with the supplied v1.00 BIOS matches the full area-4 trace and reaches
  STG2A. NTSC contact, dash, both PCE II strengths, spell, negative controls,
  exit, checkpoint and cold Continue pass, including restoration at X=86. Event AI, off-route actor behavior and the animated
  HUD remain open. The static-save trace is not a native gameplay recording.
- `game/src/stage1.c` and `stage1_all_*` are an older PCE-stage experiment.
  The map/tile relationship was not verified and the current makefile does not
  build that source. See [the Stage 1 correction](stage-1-correction.md).

**Priority: complete PCE Stage 1 before moving to the later stages.** The
static `.stg1a.mc1`, initializer `$42A3`, and PCE frame routines provide the
four area maps, streams for areas 1 and 4, and measured movement/collision data
for areas 1, 2 and 4. A full `$42D8` run from the static area-3 save now
supplies an auto-script of BAT states and early sprite pixels, but `$21` bit 2
keeps player control disabled. Four event templates and source animation
sequences are decoded; event names and complete AI are unknown. The area-2
wrapper now resets its 64-sprite budget each source update and emits the full
SAT through update 120. Type 16's two-part Q4 trajectory and Type 17's
one-update follow are implemented in `stage1a_state.c`. The user-specified
`H:\mednafen-1.32.1-win64\mcs` contains STG2A (`.mc0/.mc1`), STG2C (`.mc2`),
STG4A (`.mc3/.mc9`) and STG3A (`.mc4/.mc5`), but no STG1A gameplay state;
`mcs+` is absent. The area-4 → STG2A visual handoff is captured in US/NTSC
with the supplied v1.00 BIOS. Type 2 contact and RUN+DOWN hit, both PCE II wave
strengths, spell, facing-away and no-attack controls all pass in NTSC.
`STAGE1A.MMD` still needs a synchronized live PCE VCE capture and off-route
actor evidence. HUD timing is partially measured: source-rendered
room IDs 0, 1 and 3 show no HUD during their first 30 neutral updates, while
the room-2 auto-script shows it at update 384 and hides it again by update 1027.
The 1,027-frame software comparison reproduces those map states exactly. The
PAL capture at the end of that script has entered room 3 with no HUD. A PAL
capture at update 384 now confirms the HUD-visible interval. The PCE II action
mapping is supported by the System Card poll trace and the original game
routines.
The captured area-3 path is a 1,027-update auto-script and already matches the
source frames in software; it does not contain a control phase. Replaying the
complete source wrapper for 1,100 updates with neutral input, held RIGHT, and a
one-update PCE II press leaves the rendered frames, VRAM, CRAM, player/camera
coordinates, actor frames and script counters identical; that comparison did
not include the horizontal speed byte. A direct 1,027-update neutral-vs-RIGHT
trace shows RIGHT changes signed `$24B9` from 0 to 4, 8, 12, 16, then 20 by
update 5, while `$21=$04`, player/camera coordinates, SAT, script/runtime
state and six selected rendered frames remain identical. The measured route
therefore receives RIGHT in the speed field but produces no player
displacement. This does not establish behavior at alternate starts or
off-route branches. The action's visual frames and PCE II trigger are
established. The observed source route has no
active actor in area 1, Types 16/17 in area 2, Types 19/20/22 in the scripted
area 3, and Type 2 in area 4. The first five event types are excluded from PCE
contact and dash damage; Type 2 is the only observed combat enemy. Check for
alternate spawns and off-route behavior if an STG1A gameplay save becomes
available.
Do not treat the CITY route or the old ten-screen map experiment as evidence
that STG1A is complete. Finish and integrate it before starting later stages,
then follow the disc order listed below.

The project also contains experimental modules for later `STG` blocks. Captured
windows, manually approximated collision, enemy placement, movement, combat,
and exits are prototypes unless a section below identifies specific PCE data
and runtime checks. Several scenes still use placeholder sprites. The main
progression loop remains a demonstration route and does not claim to match the
PCE story order. Captured windows may overlap, and falling outside an
approximated surface can return the player to a scene spawn.

## Mega Drive target profile

The confirmed output is **320×224 at 60 Hz (US/NTSC)**, using a 40×28-cell
viewport for `STG1A`. The target build enables H40/V28; other scenes and the
title still use H32. The previous EU/PAL ISO for the STG1A entry comparison is
`build/stg1a-room1-walk-eu-pal-r2.iso` (3,344,384 bytes, SHA-256
`0da2bdbba94fd867e379d8ed22f9c4cc111cdbd0f5372fe14a1f7d8a54502a68`), compiled with `tools/build_megacd.ps1 -Region EU -Video PAL`.
Four H40 actor samples and their backgrounds pass direct image comparison in a
diagnostic build with US security code and PAL VDP mode, which reports 59.923 Hz.
That diagnostic profile is historical; it does not validate the current
US/NTSC target. The local EU BIOS used for the earlier PAL capture is
`build/campaign-save-pal-20261203/system/bios_CD_E.bin` (MD5
`E66FA1DC5820D254611FDCDBA0662372`). In the current-source Genesis Plus GX run,
VDP registers in the PAL capture confirm H40/V30: `R1=$7C` enables PAL's 240-line mode and
`R12=$81` enables 40-cell/320-pixel width. The screenshot is 320×240 at
49.701 fps. Rows 224–239 render black in the tested area-4 scene; the capture
is not clipped to 224 lines. The PAL target's four 16-color CRAM lines carry
backgrounds, actors and effects within the 64-color limit. See [the hardware
limits and conversion rules](hardware-limits.md).

The port preserves the PCE's 8×8 pixel art at 1:1 scale. `STG1A` uses a
40×32-cell area crop beginning at PCE BAT row 7, matching the runtime BYR=$38
scroll. The NTSC target displays 40×28 cells in H40/V28; the previous EU/PAL
comparison used V30. Plane B receives the extracted 40×4
BAT region labeled HUD. Its visible state follows the room script: PCE captures
show no HUD during the first 30 neutral updates of room IDs 0, 1 and 3, and
the room-2 script brings it into view at source update 384 before hiding it
again by update 1027. Software rendering matches all 1,027 frames; the PAL
capture at script completion is HUD-free, and PAL frame 3333 shows the HUD at
update 384. Area 1
extends to 104 columns and streams through a 64-column Plane A ring, the VDP's
512-pixel horizontal map width. Each area remaps background colors across MD
lines 0–2, with line 3 reserved for Valis, within the 64 shared CRAM entries.
The intro script temporarily assigns 13 captured sprite colors to line 3,
restores the room palette at source update 9, then loads the later script
palette at update 608. The base room/HUD/player atlas occupies tile IDs
0–836. Area 2 adds 960 event tiles at IDs 837–1796 (528 Type 17 and 432 Type
16); area 3's auto-script uses 112 map tiles at 837–948 and 160 sprite tiles
at 949–1108. Area 4 loads 256 action and damage-animation tiles at 997–1252,
before the Type 2 pack at 1280–1443. These area-specific
allocations reuse VRAM; the highest index currently documented is 1,796 of
the VDP's 2,048 patterns.
The earlier 398-tile area-3 event extraction is an offline analysis asset;
the runtime room-2 actor replay is a separate pack. The main 68000 handles input, source-rate
physics, map streaming and VDP updates; the Sega CD's second 68000 and Word
RAM can stage CD assets, but do not expand the video limits.

The NTSC target refreshes at 60 Hz, matching the Japanese PCE source cadence.
STG1A advances one source update per VBlank. Enemy AI, attacks,
invulnerability timing and the remaining areas still need source decoding.

Captured SAT entries include multi-cell sprites from gameplay, HUD and enemies.
`tools/render_pce_state.py` composites them over the saved BAT and can write a
labeled sprite atlas, so future sprite extraction can be checked in scene
context. The coast and forest use four player frames from their respective CDRAM
frame descriptors and VRAM patterns.

`tools/capture_runtime_state.py STATE.mcX OUTPUT.png` resumes a gameplay save
state in the local PCE emulator, advances with RIGHT, and renders the live
VRAM and SAT table. It also saves raw VRAM, CRAM, SAT and a JSON report beside
the image, without reading disc sectors. It restores the save state's 2 KiB
`SaveRAM` section as well. A STG2C trial confirms that movement updates the
live SAT, but did not expose a new BAT window. After 3,267,724 CPU steps the
emulator reaches `$2031` in work RAM; the preceding `RTS` at `$9BD2` returns to
`$1EC3` with `MPR0=$FF`, so `$6B` is a symptom of invalid control flow through
the I/O page rather than a missing HuC6280 instruction. Four STG blocks
(STG3B, STG4B, STG4C and STG5A) still need actual gameplay captures or
a working stage loader.

The newer `--real-bios-vsync` path uses the approximate frame clock in
`tools/pce_timing.py`. Resuming the root STG2C corridor state for 2.7M steps
with either RIGHT or neutral delivered nine VBlank IRQs, but both runs
rewrote all 4,096 BAT words and 30,720 VRAM words; the rendered result is blue
stripes, not a usable stage view. RIGHT and neutral differ by only two VRAM
bytes and two SAT bytes. This is not evidence of player movement or a
new BAT window, so it has not been integrated as a scene.

The unshimmed New Game trace now uses the complete `ValisDisc` TOC and runs
beyond the startup overlay into the executable track-20 `ACT0` visual module.
It reads LBA 4416–4427, track-2 data at LBA 4740–4751, 4752–4771 and
4770–4801, and track-20 data at LBA 52450–52473, 52478–52493 and
52494–52513, then starts CD-DA track 8. In the extended run, the CPU advances
through 1,127 VBlank interrupts and stops at `$20D8` on opcode `$0B`, after a
VBlank callback at `$4D3A` in the wrong MPR2 bank executes a `JSR $0000` at
`$4D41`. No `STG` block is read. This advances the boot investigation but
does not change the missing-stage list.

The original capture sets are:

* the **first set** sits in the repository root (`Valis III (Japan).…mc0` …
  `.mc4`) and produced the STAGE2 / STAGE2B modules and the original STAGE3A
  capture; its root `.mc3` is a separate STG2C corridor capture;
* the **second set** (re-saved by the user) sits in `states/` and produced
  STAGE2C (the dungeon) and STAGE2A2 (the seaside room).  Note that the file
  names collide with the first set but the contents differ: the old `.mc2` is
  STG2B, the new `.mc2` is STG2C.

`states/stg3a_additional.mc4` preserves a later Mednafen capture found locally.
Its BAT supplies the current two-screen STAGE3A background: row 32, columns
0-63, with the captured colors repacked exactly into Mega Drive palette lines.
It is still a prototype scene with authored collision and enemy behavior. It
does not supply any of the five remaining uncaptured STG blocks.

The root `Valis III (Japan).…mc9` save state is STG4A (sequence byte `06`,
track-2 sector 544). Its CDRAM has the `STG4A` header at offset `0xA000`; with
MPR5=`$85`, that bank is visible at logical `$A000-$BFFF`. The header and next
`0x264` bytes match the disc block exactly, then runtime memory diverges at
block offset `0x464`. Its BAT contains a cemetery background in rows 6-31,
columns 0-33, using palettes 1-4. The saved BG scroll `(39,244)` points into
mostly empty BAT rows, so the normal viewport render is mostly black with the
HUD; the full BAT crop shows the captured terrain. Raw memory and extracted
background tiles are in `build/state_mc9/`, with previews in `build/gfx/`.
This capture now supplies the optional `STAGE4A.MMD` scene. Its palette is
recolored toward a generated retro-art concept inspired by Pyron; the tiles and
map retain their captured shapes. Collision and enemy behavior are prototypes. The player frame comes from the STG4A capture; the enemy frame comes from another PCE capture, with a shared reduced palette.

The root `Valis III (Japan).…mc3` capture is also STG2C. Its BAT row 34,
columns 32-63 gives a clean blue-and-gold corridor window, now packed into the
optional one-screen `STAGE2CB.MMD` scene. Its floor and enemy behavior remain
prototypes.

The second STG2C capture (`.mc3`) contains a landscape as well as the HUD.
At scroll 295,500, its single 64x64 BAT shows sky, mountains, forest and water.
The wrapped crop at column 32, row 62 avoids the HUD and is packed into the
single-screen `STAGE2CG.MMD` optional scene. Empty map bands remain, so it is
an experimental snapshot and not a complete room.
The capture is packed with:

```
py -3 tools/pack_state_window.py "states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.mc3" stage2c_green_state 1032 62 --reserve-line3 8,9,15 --pack-all-palettes
```

| PCE block | sector | save state | Mega CD module | status |
|-----------|--------|------------|----------------|--------|
| STG1A | 304 | `states/…stg1a.mc1` + runtime probes | `STAGE1A.MMD` | four maps/HUD and the 1,027-update area-3 script match the source; 237 area-4 updates, NTSC actions, handoff and Continue verified in H40/V28; live VCE, off-route actors and camera post-hit path remain open |
| STG2A (room 1) | 344 | root `.mc0` | `STAGE2.MMD` (9084 B) | scene prototype |
| STG2A (room 2, seaside) | 344 | `states/…mc1` | `STAGE2A2.MMD` | coastal lance encounter |
| STG2B | 384 | root `.mc2` | `STAGE2B.MMD` | forest encounter |
| STG2C (dungeon) | 424 | `states/…mc2` | `STAGE2C.MMD` | four-screen route; captured player and fire actors |
| STG2C (corridor) | 424 | root `.mc3` | `STAGE2CB.MMD` | one-screen corridor snapshot |
| STG2C (green room) | 424 | `states/…mc3` | `STAGE2CG.MMD` | one-screen landscape prototype |
| STG3A | 464 | `states/stg3a_additional.mc4` | `STAGE3A.MMD` | two-screen scene prototype |
| STG3B | 504 | — | — | pending state |
| STG4A | 544 | root `.mc9` | `STAGE4A.MMD` | one-screen prototype; emulator checked |
| STG4B | 584 | — | — | pending state |
| STG4C | 624 | — | — | pending state |
| STG5A | 664 | — | — | pending state |

## PCE campaign order

Follow the ten PCE blocks in track-2 sector order. Room counts are from the
`STG` headers; optional modules and duplicate room snapshots are not yet the
PCE campaign progression.

| order | PCE block | sector | areas/rooms | current status |
|---:|---|---:|---:|---|
| 1 | STG1A | 304 | 4 | active; maps/HUD, area-3 auto-script, all 237 area-4 updates, NTSC combat/actions, handoff and Continue verified; camera post-hit path, live VCE and off-route actors remain open |
| 2 | STG2A | 344 | 3 | two room prototypes |
| 3 | STG2B | 384 | 2 | forest prototype |
| 4 | STG2C | 424 | 4 | dungeon plus corridor/landscape prototypes |
| 5 | STG3A | 464 | 3 | ice-castle prototype |
| 6 | STG3B | 504 | 2 | no gameplay save state |
| 7 | STG4A | 544 | 2 | cemetery prototypes |
| 8 | STG4B | 584 | 3 | no gameplay save state |
| 9 | STG4C | 624 | 3 | no gameplay save state |
| 10 | STG5A | 664 | 4 | no gameplay save state |

Keep the current selector/demo route separate until each earlier PCE block is
playable and its exits lead to the next block above.

Six of the ten blocks have data represented in ten scene prototypes.
The four uncaptured blocks (STG3B, STG4B, STG4C and STG5A) still need gameplay
save states. A capture alone does not make a complete stage.

## STG1A runtime rooms and H40 tile conversion

The supplied `.stg1a.mc1` contains `STG1A` at CDRAM offset `$A000`. Its saved
viewport scroll `(0,244)` hides the usable art, but the resident PCE room
initializer at `$42A3` reconstructs each area from the live CDRAM/BaseRAM. The
room descriptors are at `$A014`, eight bytes per area; bytes 4–5 are the spawn
coordinates and bytes 6–7 select an X or Y transition threshold. The PCE
updates the room index in order. Area 4's initializer reaches dispatch code
`$CE9E`; its subsequent game flow is not yet classified.

`tools/probe_stg1a_rooms.py` starts from the save and runs the initializer for
room IDs 0–3. Each map snapshot completes without a disc read. The runtime BAT
differs from the saved room 0 by 0, 892, 1,150 and 879 words respectively. The
PCE sets BYR to 56, so the Mega Drive packer crops BAT row 7, column 0 into a
40×32-cell plane. H40/V30 shows the first 40×30 cells at 320×240. A separate
40×4 BAT region from rows 50–53 was extracted as the HUD asset. Each room gets
its own palette remap: background and HUD use lines 0–2, and the four captured player poses keep line
3. The shared atlas now has 644 tile variants, plus 192 actor tiles and one
blank tile (837/2,048 VDP tiles). Area 1's 104×30, area 3's 200×30 and area
4's 53×30 maps are packed column-major. The 68000 streams area 1 through a
64-column Plane A ring and loads area 4 into the 64×32 Plane A before applying
the source camera scroll. The full-loop static-save trace now packs area 3's
23 BAT states and its short visible sprite sequence; it still does not reveal
an interactive area-3 player/camera path. See the full-loop comparison below.

`tools/compare_stg1a_room_pack.py` compares each packed map against the PCE
runtime BAT at the PCE's `(0,56)` scroll, and the HUD asset against its saved
BAT region. All 81,920 playfield pixels and 10,240 HUD pixels per area match
the converted PCE CRAM colors exactly. This verifies extracted pixels and
palette mapping, not the HUD's on-screen timing. Side-by-side captures are in the
[four-area montage](../build/stg1a-review-20261203/room-pack-comparison/room-montage.png)
and [comparison report](../build/stg1a-review-20261203/room-pack-comparison/report.json).
Rebuild the snapshots, assets and comparison with:

```powershell
py tools/probe_stg1a_rooms.py
py tools/pack_stage1a_overlay.py
py tools/pack_stage_actor_frames.py
py tools/pack_stage1a_rooms.py
py tools/compare_stg1a_room_pack.py
py tools/probe_stg1a_stream.py --room 0 --sweep-axis x --sweep-end-pixels 512 --capture-every 1 --out-dir build/stg1a-review-20261203/live-stream/room0-full-sweep
py tools/probe_stg1a_stream.py --room 2 --sweep-axis x --sweep-end-pixels 3840 --sweep-anchor-y 64 --capture-every 1 --out-dir build/stg1a-review-20261203/live-stream/room2-full-sweep-vram
py tools/probe_stg1a_stream.py --room 3 --sweep-axis x --sweep-end-pixels 105 --sweep-anchor-x 143 --sweep-anchor-y 720 --capture-every 1 --out-dir build/stg1a-review-20261203/live-stream/room3-full-sweep-vram
py tools/compare_stg1a_stream_map.py --room 0
py tools/compare_stg1a_stream_map.py --room 2
py tools/compare_stg1a_stream_map.py --room 3
py tools/extract_stg1a_event_objects.py
py tools/probe_stg1a_event_animations.py
py tools/probe_stg1a_event_objects.py
py tools/pack_stg1a_event_objects_md.py --emit-game-assets
py tools/probe_stg1a_event_render.py
```

`STAGE1A.MMD` streams area 1 and uses measured source acceleration, friction,
jump hold, gravity and the 60/50 PAL update ratio for areas 1–2. The source
floor scan confirms a continuous y=208 floor in area 1 and a y=208 floor/gap/
floor sequence in area 2. The held-input trace clamps the falling player at
local x=155 below y=248, then reaches the exit at y=368. Area 4's floor scan
lands at global PCE y=720 for 32 samples across x=0–248; a right-input trace
clamps at x=248 with camera X=105. In that per-routine synthetic trace, `$C23C`
reaches the probe's `$E3C4` stop after 88 updates at the wall; this is not a
confirmed disc/module switch. A separate full-dispatch diagnostic with the
control gate cleared reaches player anchor x=240/camera X=97 and also stops at
the resident wait loop, with room ID still 3. The area-4 exit remains unknown.
Other collision shapes, attacks, animated HUD and event AI still need decoding
or gameplay evidence. I rechecked both Mednafen folders:
`H:\mednafen-1.32.1-win64\mcs` has seven saves, all from later blocks: STG2A
(slots 0 and 1), STG2C (slot 2), STG3A (slots 4 and 5), and STG4A (slots 3
and 9). The workspace `states/` archive has eight states: one static STG1A,
two STG2A, two STG2C, two STG3A and one STG4A. There is still no STG1A
gameplay save. The contact sheet supplies selected poses, not continuous
gameplay.

`tools/probe_stg1a_stream.py` runs the original PCE frame-routine sequence and
advances the camera in 16-pixel steps to camera X=512 in area 1 and X=3,840 in
area 3 (1,280 pixels from its initial X=2,560), and to X=105 in area 4. The
stream extractor
keeps the last source VRAM pattern used while each cell is in the real PCE
256×224 viewport, because the PCE reuses tile IDs while loading the long room.
`tools/compare_stg1a_stream_map.py` checks all 33 area-1, 81 area-3 and 8 area-4
camera positions: 6,995,968 pixels overlapping the PCE view match the Mega
Drive maps exactly. Area-1 columns 96–103, area-3 columns 192–199 and area-4
columns 45–52 are lookahead beyond the PCE's 256-pixel viewport; they come from
the final BAT and remain unverified. Reports and montages are in:

- `build/stg1a-review-20261203/live-stream/room0-full-sweep/stream-map-comparison/`
- `build/stg1a-review-20261203/live-stream/room2-full-sweep-vram/stream-map-comparison/`
- `build/stg1a-review-20261203/live-stream/room3-full-sweep-vram/stream-map-comparison/`

Each sweep also writes the full software-rendered 320×240 Mega Drive viewports
to the corresponding `mega-drive-320x240/` folder; those are map renders, not
captures from a running Mega CD emulator.

The retail blocks contain 1,792 raw 4bpp tiles each, starting at logical
payload offset $6000 (sector 12), followed by palette/text and a raw,
undecoded variable-data slice. The first 1,024 tile patterns match PCE VRAM
indices $100-$4FF exactly in both supplied STG1A and STG2A states. The
earlier $6E40 offset was a physical raw-track address and included MODE1
sector gaps when treated as a logical payload offset.

The heuristic 32×24 map candidate at STG1A block offset $29F0 has 167/768
cells whose direct tile patterns resolve against the save VRAM, but zero exact
BAT cells in any tested window. It remains an unverified binary region, not a
recovered room map. See the
[STG1A map correlation](../build/stg1a-review-20261203/disc-map-correlation.json)
report.

The earlier full gameplay replays remain unusable: shim mode does not advance
the room and the real-BIOS VSync path corrupts the BAT after nine VBlank IRQs.
The direct `$42A3` call reconstructs maps but does not run gameplay. The
separate `tools/probe_stg1a_stream.py` calls the original frame routines after
that initializer. Descriptor interpretation is supported by `$78EB–$7951`,
which compares player X or Y with the room exit byte and advances the index.
The STG1A event handler also spawns object types 17 in area 2 and 22, 19 and 20
in area 3; these remain unclassified IDs, with no verified names or complete
AI descriptions.

### STG1A first-area streaming and player movement

The local save inventory still has no STG1A gameplay save or input movie, so
the first-area sweep is generated by setting the PCE camera to successive
16-pixel positions and executing its complete frame-routine sequence. The
probe captured 33 PCE frames from camera X=0 through 512 and saved each source
VRAM version. Since the PCE reuses pattern indices while streaming, the packer
chooses each cell's pattern from the last frame where that cell was inside the
real 256×224 viewport. The 104×30 Mega Drive map then compares exactly against
all 33 PCE viewports: 1,892,352 pixels, zero color mismatches, across world
columns 0–95. Columns 96–103 are lookahead beyond the PCE viewport; their
patterns come from the final source BAT and are not yet independently visible
in a source screenshot. The [frame comparison montage](../build/stg1a-review-20261203/live-stream/room0-full-sweep/stream-map-comparison/frame-comparison.png)
and [per-frame report](../build/stg1a-review-20261203/live-stream/room0-full-sweep/stream-map-comparison/report.json)
show the overlap.

The original movement, gravity and collision routines `$4CD9` and `$62AD` were
measured with synthetic input. Horizontal acceleration changes speed by 4 up
to ±20, then the PCE's displacement table yields 1.5 pixels per update at top
speed; neutral friction changes speed by one. Jump starts at vertical speed
−5, may be held for at most 19 source updates, then gravity rises to speed 10.
Area 1 has floor y=208 and exit x=752; its camera follows near screen x=143 in
16-pixel steps to x=512. Area 2 has floor y=208 through local x=128, a gap from
x=136–248 and floor from x=256; falling to y=368 reaches its measured exit.
`STAGE1A.MMD` now reproduces this motion with Q8 horizontal fractions, floor
collision and the 60/50 PAL accumulator. Area 4 additionally supports the
continuous y=208 floor, x=248 wall and a camera that holds Valis at screen x=143
until camera X=105. Its stream map compares exactly over 8 PCE views (458,752
pixels; columns 0–44). A diagnostic full `$42D8` run in area 4 with the
player-control gate cleared reaches player anchor `(240,720)` and camera X=97;
the frame call then stops at the resident `$E3C4` wait-loop address with room
ID still 3. This override is not gameplay evidence and does not classify the
stage exit. Its trace is
[`room3-right-300.json`](../build/stg1a-review-20261203/full-frames/room3-right-300.json).
Area 3 now has an auto-script reconstruction. In the complete 1,027-update
source trace, the control gate stays set until the room changes to area 4;
this capture contains no interactive player segment. Earlier input/floor probes
called room routines without the full dispatcher, so their velocity and floor
results are not authoritative. In the real `$42D8` loop, zero-page `$21` bit 2
is set and `$4CD9` returns before player physics; clearing the bit enables
movement only as a diagnostic override. The short room-index probe from area 2
reaches area 3 at update 108 and returns at `$E3C4`; the separate full-loop trace
from the static area-3 save runs 1,027 updates before changing to area 4. The
probe stops at the resident wait-loop address `$E3C4`; that stop is not an
identified disc/module handoff. The trace supports the observed scripted
sequence, not an unobserved control phase. The
area-4 camera, collisions and exit still need complete source comparison.

### STG1A event object art and animation

The 19-byte templates at CDRAM `$A09C + type*19` provide each object's class,
state byte, animation ID and PCE sprite palette. `tools/extract_stg1a_event_objects.py`
uses the frame descriptors at `$A7E4` and sprite palettes at `$A464` to export
12 source frames as indexed Genesis tile data and a [PCE art atlas](../build/stg1a-review-20261203/event-objects/atlas.png).
The visual shapes are now available, but the IDs still have no verified game
names or AI descriptions.

`tools/probe_stg1a_event_animations.py` runs the original animation selector
`$67F7` and update routine `$67DD` without disc reads. It confirms type 17
stays on frame `$65`, type 22 on `$7D`, type 19 alternates `$32/$33` every two
source updates, and type 20 cycles `$34–$3B` with each frame lasting two source
updates. This checks animation timing only; collision, damage and full game
timing are not included.

`tools/probe_stg1a_event_objects.py` now runs `$42A3`, the actual area event
handler, and `$584D` for 16 source updates. It confirms 12.4 fixed-point pixel
coordinates: X is stored at `$2569/$2582`, Y at `$2537/$2550`, and `$D6/$D7`
carry X/Y into `$5729`. In area 2, type 17 is at world `(2168,208)` with camera
X 2048; in area 3, type 22 is `(2632,32)`, type 19 `(2728,32)`, and type 20
`(2728,288)` with camera X 2560. In the isolated 16-update object probe, type
19 advances Y 12 pixels and type 20 advances Y 6 pixels. The complete `$42D8`
loop also moves type 22 by 8 raw 12.4 units per update (0.5 pixel); type 17
remains stationary.

An earlier version of `tools/probe_stg1a_event_frame_loop.py` called 28 frame
routines directly and reported false stop points at Y=320.25/320. The complete
outer dispatcher `$42D8` also runs frame preparation `$6DAE/$53F1`; with that
dispatcher, type 19 reaches world Y=332, type 20 Y=438, and type 22 Y=232
after 400 updates; none becomes stationary. However, the source SAT has 0
entries from update 10 through update 400 in this static-state replay. These
positions therefore show internal object updates, not verified visible
gameplay. The Mega CD port applies the measured rates and clips against the
320×240 viewport, but sprite visibility/timing still needs an active save. The
[corrected full-loop trace](../build/stg1a-review-20261203/event-objects/outer-loop-room2-400.json)
contains each source update and object state; the
[PCE frame samples](../build/stg1a-review-20261203/event-objects/pce-room2-neutral-samples-1-100-200-400.png)
show updates 1, 100, 200 and 400.

The area-3 static-state initializer starts at player raw coordinates
`(43520,1024)` and camera `(40960,0)`. The earlier per-routine input scan did
not call the complete dispatcher. In a full `$42D8` update, `$4CD9` returns
before player physics while zero-page `$21` bit 2 is set; this bit is set by
the room/state setup. Clearing it makes movement and gravity run, but that is a
diagnostic override, not proof that the saved state is a playable area. With
the normal bit set, the internal camera Y advances while VDC scroll Y remains
56, and the player-coordinate fields stay cleared. A pressed `$04` still
reaches the `$E3C4` handoff sentinel from `$CCF0`; the probe stops before CD
handling, so this is not a verified area exit. The full-loop probes are in
[`outer-loop/`](../build/stg1a-review-20261203/outer-loop/); the earlier bit
scan and handoff checks remain in
[`button-scan-room2/`](../build/stg1a-review-20261203/button-scan-room2/)
and [`bit04-checks/`](../build/stg1a-review-20261203/bit04-checks/).
The captured area-3 sequence is a scripted interval: `$21` bit 2 stays set
through all 1,027 source updates before the room changes to area 4. An interactive
phase is not present in this trace.

The input path is now traced from the System Card fields at `$2228/$222D` into
the player zero-page buffers. PCE I writes `$01` and PCE II writes `$02` to the
first new-press slot; `$46E4` copies that slot to `$22` and `$2228` to held
buffer `$23`. The area-4 action branch at `$487C` tests bit 1 of `$22`, so PCE
II triggers the visual action. In the supplied static state, room IDs 0–2 have mode `$2378=3`; room
ID 3 has mode 0. A complete `$42D8` update with `$22=$02` in room 3 changes animation state through
`$4FC4`: `$243C` and `$240A` become 6, `$2455` and `$2487` become 4, and
`$246E` becomes 10. `$47C9` sets timer `$239A` to 10. The first neutral update
has four SAT entries; the first `$22=$02` update has five. The action SAT count
then varies through update 12 and is zero from update 13, while the neutral SAT
list is present through update 16 and zero from update 17. `$243C` remains 6
through update 23 and returns to 0 on update 24. The sprite composition changes
on the first input update; its meaning is not classified. The full dispatcher
was used for these captures with a one-update `$22=$02` edge and `$23=$02`
held input. This establishes the source action path, but the save is static;
it does not establish native gameplay timing or original CD/VBlank cadence.
The separate
`$CE9E` probe returns after 246,473 CPU steps without disc reads. No sword hit,
damage, or enemy response is confirmed.

The [PCE-to-Mega Drive comparison](../build/stg1a-review-20261203/action-input/pce-action-vs-megadrive-current.png)
shows the first neutral/input-bit-`$02` update beside the port's current idle
pose; the Mega Drive panel is rendered from assets and map data, not captured
from an emulator. The [first 12 updates](../build/stg1a-review-20261203/action-input/pce-action-first-12-updates.png)
show frames from the complete source dispatcher while SAT entries are still
being drawn. The [30-update `$22=$02` trace](../build/stg1a-review-20261203/outer-loop/room3-bit02-30.json)
and [PCE frame sequence](../build/stg1a-review-20261203/outer-loop/pce-room3-bit02/)
preserve state and images. The four 30-update source traces are in
[`build/stg1a-review-20261203/action-input/`](../build/stg1a-review-20261203/action-input/).

`tools/pack_stg1a_event_objects_md.py` prepares the observed objects across
the four Mega Drive CRAM lines while preserving every background, HUD and
player-referenced palette word. The first combined area-2 pack used 528 event
tiles (1,365 VDP tiles including the shared atlas); it was later expanded to
include Type 17's timed animation, as recorded at the end of this status. The
analysis pack extracts 398 event tiles for
area 3: types 19 and 20 remain exact in line 3, and type 22 now matches all
2,919 opaque pixels exactly across lines 0–2. The previous Type 17-only
palette baseline used four palette-line layers and matched 555/567 RGB pixels
(97.88%); the combined Type 16/17 allocation is documented below. The earlier
398-tile event sprite blob for area 3 remains an analysis asset; the runtime
auto-script uses the separate Type 19/20/22 replay pack. The initial
single-line results under
[`event-objects/md-adaptation`](../build/stg1a-review-20261203/event-objects/md-adaptation/)
are retained as a baseline. The updated [area-2 comparison](../build/stg1a-review-20261203/palette-line-layers-v2/room1_frame_comparison.png),
[area-3 comparison](../build/stg1a-review-20261203/palette-line-layers-v2/room2_frame_comparison.png)
and [report](../build/stg1a-review-20261203/palette-line-layers-v2/report.json)
show both adapted sprites. Running the packer with `--emit-game-assets` writes
the event blobs for analysis and regenerates `game/src/stage1a_event_assets.h`
with per-chunk palette, frame and animation-sequence tables.

`tools/probe_stg1a_event_render.py` executes each area's original handler and
per-object renderer `$5B96` (including `$7952/$796C/$D4BE`), then compares the
generated PCE SAT components to the source descriptors. All four object
layouts match exactly. The verified screen anchors are type 17 `(120,200)` in
area 2, then types 22 `(72,24)`, 19 `(168,24)` and 20 `(168,280)` in area 3.
Type 17's event high bit produces horizontal flip. The [runtime PCE-to-MD
scene comparisons](../build/stg1a-review-20261203/event-objects/runtime-scenes/)
show the actual source SAT positions over the PCE map beside a 320×240 render
from the MD room resources; both backgrounds have zero color mismatches. This
is a source-render probe, not a synchronized gameplay recording or an emulator
capture of the Mega CD build. `STAGE1A.MMD` now loads the room-specific sprite
tiles at VDP tile 837, draws the four observed instances in linked SAT slots,
uses their source anchors and flip flag, and advances types 19/20 with their
measured 12.4 movement and two-update animation steps. The PAL build converts
50 display frames to 60 source updates with a 6:5 accumulator. The 120×48 type
22 is split into eight VDP sprites no larger than 32×32; the first area-3
composition uses 13 SAT entries including Valis, within the VDP's 80-sprite
frame limit. Type IDs still
have no verified names or AI classification, and the renderer currently covers
only these four observed instances.

The local `mcs` folder has no STG1A gameplay save, so collision outside the
measured floor/gap samples, attacks, damage and the last two area transitions
still need source decoding or gameplay evidence.

### PCE ↔ Mega CD frame samples

The PCE contact sheet contains 20 selected snapshots from frames 40–480. The
backdrop stays fixed in these samples. Sprite matching locates the same idle
pose at frames 40–100 and 150–200, a jump at 125, one walking pose at 225, then
the idle pose 30 pixels farther right from 250–480. The full sample-by-sample
mapping and the four direct image comparisons are in the
[frame comparison report](../build/stg1a-review-20261203/frame-by-frame/README.md).

| PCE frame | PCE descriptor | Mega CD frame | Opaque pixels within 20 RGB levels | Mean channel error |
|---:|---|---:|---:|---:|
| 100, idle | `$8636` / `$AF18` | 2550 | 585/585 | 6.686 |
| 125, jump | `$AF6F` | 2412 | 581/581 | 6.225 |
| 225, walk | `$8667` / `$AF49` | 2603 | 586/586 | 5.981 |
| 250, idle after moving right | `$8636` / `$AF18` | 2710 | 585/585 | 6.686 |

All four direct PCE screenshot-to-Mega CD actor crops have maximum RGB error
14. Background comparisons exclude the PCE HUD and both actors; after the
Mega CD's 9-pixel vertical scroll adjustment, 94.5–94.6% of the remaining
pixels are within 20 RGB levels, with mean channel error near 5.3. The
[idle](../build/stg1a-review-20261203/frame-by-frame/idle-actor.png),
[jump](../build/stg1a-review-20261203/frame-by-frame/jump-actor.png), and
[walk](../build/stg1a-review-20261203/frame-by-frame/walk-actor.png) plus
[later idle](../build/stg1a-review-20261203/frame-by-frame/idle-right-actor.png)
crops show the direct comparison. At the walking and later-idle samples, the
actor's screen X matches exactly. That earlier build did not yet include the
dialog or HUD overlay.

These four PCE↔Mega CD samples came from the earlier H32/NTSC build. They are
selected snapshots, not a synchronized continuous replay: the PCE contact
sheet does not contain every emulated frame, and there is no PCE CUE or
recorded input movie in the workspace. The later H40 run below supersedes the
actor comparison. The module still lacks the complete route, combat, event AI,
the last two area exits and dialog; its extracted HUD is static. Areas 1–2 now
use source-derived player movement and partial floor collision.

### PAL H40/V30 capture

An earlier EU/PAL build of the four-room maps, first-area stream, first-two-area
physics and event sprite integration compiled into
`build/valis3-stage1a-stream-physics-pal.iso` (3,135,488 bytes). It was not
launched in the local emulator because its configured system folder has no EU
BIOS. The current EU/PAL build with the area-3 script is documented below. An earlier
The diagnostic with US security code and PAL VDP mode booted at 320×240 H40/V30
but reported 59.923 Hz. That hybrid run does not certify the requested EU/PAL
50 Hz runtime.

The earlier H40 verification of the single-room player-art build compares four representative full-screen samples:
PCE frames 100, 125, 225 and 250 with Mega CD frames 2550, 2412, 2603 and
2710. All 2,337 opaque actor pixels match within 20 RGB levels, with maximum
error 17. The remaining pixels outside HUD, actors and frame-250 dialog match
100% within 20 levels (mean error 3.25–3.68). A separate actor-only comparison
covers all 20 selected PCE contact-sheet samples: all 20 screen X positions
match, all visible actor pixels pass within 20 RGB levels, and maximum direct
PCE-to-Mega CD error is 14. The last four contact-sheet panels clip the actor's
bottom, so those rows compare 509 visible opaque pixels. Plane B is offset down
16 pixels to align the HUD; the extracted bar values and clock remain static.
These gameplay captures validate the previously extracted actor art, not the
new four-room module's movement or transitions. PCE source-routine probes and
the stream-map comparison validate maps and measured motion separately. See
the [H40 comparison report](../build/stg1a-review-20261203/pal-runtime-40x32/H40-frame-comparison.md)
and the [20-sample actor montage](../build/stg1a-review-20261203/pal-runtime-40x32/direct-frame-check-3/STG1A-20-sample-actor-comparison.png).

### Area 3 full-loop script and frame comparison — 2026-12-03

The supplied STG1A save is a static state, not active gameplay. Starting from
room ID 2, the PCE probe ran the real `$42D8` outer dispatcher with neutral
input and its `$21` bit 2 left set. It completed 1,027 source updates; the room
index then advances to area 4 (ID 3). The probe stops at resident wait-loop
address `$E3C4`; that stop does not identify a new disc module or stage exit.
The VDC scroll remains `(0,56)` during this run. `$29E8` changes as a separate
camera/script variable and is not the VDC scroll register. The full trace,
including per-update SAT entries and runtime state, is in
[`trace.json`](../build/stg1a-review-20261203/full-frames/room2/trace.json).

The BAT/VRAM has 23 distinct map states, first applied at source updates
`1, 32, 64, 96, 384, 512, 608, 640, 672, 704, 878, 889, 899, 910, 921, 931,
942, 953, 963, 974, 985, 995, 1006`. The 40×32 maps use 112 script tiles
(IDs 837–948), and the ten intro sprite patches use 160 tiles (IDs 949–1108).
This fits in 1,109 of the Mega Drive's 2,048 VDP tiles. All states fit the four
shared palette lines with zero color quantization. Seventeen late map states
reuse one pattern that had come from the event atlas; the packer now puts that
pattern in the script's own tile block, so runtime no longer needs the separate
event blob. The intro palette is active for updates 1–8, then the room palette
is restored through update 512. Update 608 switches to a four-line script
palette with 12, 12, 12 and 11 nonzero colors in its respective lines.

I also packed the visible sprite pixels from updates 1, 4, 5, 6, 7 and 8 as ten
32×32 Mega Drive sprite patches (160 tiles, IDs 949–1108). Their 13 captured
colors temporarily occupy palette line 3; the room palette is restored at
update 9. The 68000 uploads these patterns and updates the BAT map and SAT on
the measured source updates. The asset manifest is
[`stage1a_room2_script.json`](../game/res/gfx/stage1a_room2_script.json) for
the maps and
[`stage1a_room2_script_sprites.json`](../game/res/gfx/stage1a_room2_script_sprites.json)
for the sprite patches.

The frame comparison checks all 1,027 PCE background/HUD renders (256×224)
against the software-rendered Mega Drive 320×240 viewport, with ten extracted
intro sprite patches. Their 256×224 overlap contains 58,892,288 pixels with
zero mismatches. The comparison does not include the later Type 19/20/22 event
actors. The [report](../build/stg1a-review-20261203/full-frames/room2/script-comparison/report.json)
and [frame montage](../build/stg1a-review-20261203/full-frames/room2/script-comparison/frame-comparison.png)
show the result. The Mega Drive images are produced by the BAT/tile/sprite
renderer, not captured from an emulator or hardware. The 64 extra columns and
16 lower rows therefore have no matching PCE pixels in this comparison.

Rebuild the packed assets and comparison from the captured trace with:

```powershell
py -3 tools/pack_stg1a_room2_script.py
py -3 tools/pack_stg1a_room2_script_sprites.py
py -3 tools/compare_stg1a_room2_script.py
```

The EU/PAL ISO built with these assets is
[`valis3-stage1a-room2-script-pal.iso`](../build/valis3-stage1a-room2-script-pal.iso)
(3,203,072 bytes). The configured local emulator has no EU BIOS, so this build
has not been booted to verify 50 Hz timing or its VDP DMA/SAT behavior. The
full source trace supports the area-3 auto-script and has a frame-exact software
comparison. The area-4 exit is wired to STG2A from the measured PCE timing, but
it still needs a Mega CD runtime capture. The observed area-3 source sequence is
non-interactive for its full 1,027 updates and is ported as an auto-script.
STG1A still needs validated action hit/damage behavior, enemy response and
complete event AI; the PCE II action mapping is now established. Then continue in the PCE
order listed above: STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C and
STG5A.

### Area 4 exit and STG2A handoff — 2026-12-03

No active STG1A gameplay state was present in the supplied Mednafen folders, so
the exit was traced from the static STG1A state with synthetic right input in
the PCE source probe. The original retail CUE and track files supplied the CD
sectors. This is a source-routine capture with manually released VBlank waits,
not a native Mednafen movie.

The fourth room starts at player `(32,720)`. Right input reaches X=242 on source
update 143, where the PCE changes player mode and advances its script dispatch.
The player is held at the wall X=248 by update 150. After 95 more source
updates, update 238 resets the room index and requests track-2 sectors 3440 and
3441; the PCE frame shows its `Ver. 3.00 / JUST A MOMENT...` loading screen.
A 300-update neutral trace produces no CD read. `$E3C4` is the resident VSync
wait loop, and a direct `$CE9E` call changes VRAM but neither the viewport nor
CD state; neither address is the stage handoff. Traces and the captured PCE
frame are under
[`build/stg1a-review-20261203/area4-cd-backed/`](../build/stg1a-review-20261203/area4-cd-backed/).

`game/src/stage1a_state.c` now starts a 95-source-update timer when area 4
reaches X=242, then calls the existing `engine_transition_scene` API for
`FILE_STAGE2_MMD` at `(32,160)`. PAL's existing 6:5 accumulator keeps this
timer in PCE source updates rather than 50 Hz video frames. The destination is
chosen from the documented PCE campaign order: STG2A follows STG1A. The captured
CD read only proves that the retail disc loader starts; it does not identify
the loaded module, so this transition is wired but not yet runtime-confirmed.

Build command:

```powershell
.\tools\build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stage1a-exit-pal.iso
```

It produced
[`valis3-stage1a-exit-pal.iso`](../build/valis3-stage1a-exit-pal.iso) (3,203,072
bytes). The build succeeds. Local Mega CD playback remains unverified because
the configured emulator lacks its EU BIOS; the native Mednafen window also
could not be activated (`failed to activate captured window`).

### STG1A action sprite frames — 2026-12-03

The supplied `mcs` folder has no active STG1A gameplay save; its seven saves are
for later blocks (listed below). The initial extraction captured only the first
12 source updates from synthetic `$22=$02` input. It did not establish the
physical button mapping or the full animation duration; the write-level and
23-update frame audit below supersede those limits. The identity of the
separate palette-8 sprite `pattern962` remains unknown, so it stays a separate
area-4 actor.

`tools/pack_stg1a_action.py` extracts and remaps the PCE sprite patterns into
the Mega Drive resource. The sequence uses 92 Genesis 8×8 tiles at tile base
1055 (ending at 1146), within the 2,048-tile VDP pattern space. Action sprites
use CRAM line 3; palette 5 maps exactly, while palette 6 is quantized to that
line. `pattern962` uses MD palette line 0, mapped from the PCE CDRAM sprite
palette 8 at `$A564`; 34.87% of its opaque pixels match exact RGB against the
existing 64-color room palette. Its live PCE VCE palette remains unverified.
The largest action
components are 32×32 pixels, within the VDP's sprite dimensions; up to seven
dynamic action sprites are drawn per source frame, plus the separate area-4
actor. This keeps the stage within the 64-color CRAM budget
and the existing 320×240 H40/V30 viewport.

The generated resource is `game/res/gfx/stage1a_action_sprites.bin`, with its
generated definitions in `game/src/stage1a_action_assets.h`. The state module
loads it at tile 1055 and initially advanced 12 PCE source updates in area 4.
The correction below extends playback to the measured 23 updates. Mega Drive
A/C trigger it, matching the verified PCE II mapping, while B remains jump.
PAL's 6:5 accumulator preserves source-update timing.

A follow-up full `$42D8` source trace pressed `$22=$02` on update 1 while
holding right in `$23=$20`. Valis stayed at X=32 for all 12 action updates;
the matched right-only trace began moving at update 4. The port's movement lock
during those 12 visual frames matches this observed behavior. Traces are
[`room3-action-right-12.json`](../build/stg1a-review-20261203/action-input/room3-action-right-12.json)
and [`room3-right-only-12.json`](../build/stg1a-review-20261203/action-input/room3-right-only-12.json).

The software-rendered common-crop comparison covers 12 frames at 256×224 each
(688,128 pixels total). It has 2,334 mismatched pixels overall; the largest
per-frame count is 258, the worst mean absolute channel error is 0.2909, and
the final frame matches exactly. This compares the PCE source capture with a
software Mega Drive rendering of the packed assets, not an emulator capture.
Comparison image, atlas and machine-readable report are under
[`build/stg1a-review-20261203/action-port/`](../build/stg1a-review-20261203/action-port/).

The EU/PAL build command was:

```powershell
.\tools\build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stage1a-action-pal.iso
```

It produced [`valis3-stage1a-action-pal.iso`](../build/valis3-stage1a-action-pal.iso)
(3,207,168 bytes). The build succeeded, but Mega CD playback remains
unverified because the local setup has no EU BIOS and the Mednafen window could
not be activated. Confirm the area-4 handoff and use verified gameplay evidence
for combat effects and enemy response. The source poll and game code now confirm
PCE II feeds the `$22=$02` action edge. PCE Area 3 is already reproduced as an
auto-script.

### STG1A cross-area action trace — 2026-12-03

I ran the same 12-update PCE frame loop for rooms 0, 1 and 3 (areas 1, 2 and
4), comparing `$22=$02` against neutral input. Areas 1 and 2 had zero changed
pixels in all 12 frames; adding held `$23=$02` also produced no visual or
player-state change. Area 4 changed 12,770 pixels across the same 12 frames.
These source-level traces from the static save do not prove damage behavior;
the later write-level poll trace identifies PCE II as the `$22=$02` action.

`stage1a_state.c` now loads and draws the action resource only in room 3 (area
4), while keeping measured movement enabled in rooms 0 and 1. This avoids
transferring the 92 action tiles (2,944 bytes) on area 1 and 2 room loads. The
per-frame counts and difference montage are
[`cross-area-comparison.json`](../build/stg1a-review-20261203/action-areas/cross-area-comparison.json)
and
[`cross-area-difference.png`](../build/stg1a-review-20261203/action-areas/cross-area-difference.png);
raw traces and frames are in the same `action-areas` directory.

The updated EU/PAL module build completed as
[`valis3-stage1a-action-area4-pal.iso`](../build/valis3-stage1a-action-area4-pal.iso).
It has not been run in the emulator: the configured setup only has a US BIOS,
which rejects an EU image. Enemy hits/damage, full event AI, area-4 handoff and
50 Hz runtime behavior remain open. The physical PCE II action mapping was
confirmed by the later write-level probe below.

### PCE controller input and action mapping — 2026-12-03

`tools/capture_runtime_state.py` accepts `--joy-low` and `--joy-high` active-low
PCE nibbles and records writes across the System Card pad buffers. With real
System Card VSync, PCE I (`--joy-low 0x0E`) writes `$01` to `$222D` at slot 0;
PCE II (`--joy-low 0x0D`) writes `$02`. Their matching held values are `$01`
and `$02` in `$2228`. The writes occur at `$E4DB` in the System Card's five-slot
poll loop. This write-level record supersedes the earlier mixed IRQ-boundary
snapshot, which did not reliably represent the value consumed by the game.

The original game routine `$46E4` copies `$2228` to `$23` and `$222D` to `$22`.
At `$487C`, the area-4 action branch tests bit 1 of `$22`. The source chain
therefore confirms that a new PCE II press triggers the visual action; PCE I
maps to `$01` and does not satisfy that branch. The complete `$42D8` dispatcher
was replayed for 30 updates with `$22=$02` on the first update and `$23=$02`
held, producing the action animation. Mega Drive A/C remain the port's mapping
for this PCE II action. This is a source routine replay from a static save,
not a native gameplay movie, and confirms no hit, damage or enemy response.

Reports: [`physical-i-write-trace.json`](../build/stg1a-review-20261203/action-input/physical-i-write-trace.json),
[`physical-ii-write-trace.json`](../build/stg1a-review-20261203/action-input/physical-ii-write-trace.json),
and [`physical-ii-source-dispatcher.json`](../build/stg1a-review-20261203/action-input/physical-ii-source-dispatcher.json).

A separate source-only comparison injected `$22=$01` for one update through the
same area-4 dispatcher. It produced four SAT entries and changed `$2390`; the
`$22=$02` trace produced five SAT entries and the observed action-frame state.
The `$01` images and trace are in
[`room3-bit01-frames/`](../build/stg1a-review-20261203/action-input/room3-bit01-frames/)
and [`room3-bit01.json`](../build/stg1a-review-20261203/action-input/room3-bit01.json).
The later write-level poll trace maps physical I and II to these same `$01` and
`$02` new-press bits. The distinction identifies the visual action trigger,
but not a hit/damage result.

I also replayed 30 complete `$42D8` updates with the earlier IRQ-snapshot
candidate: `$22=$08` and `$23=$02`. It matched neutral on all 30 updates. The
later write-level trace shows that the actual PCE II new-press write is
`$222D=$02`; the corrected `$22=$02`, `$23=$02` dispatcher run is linked above.
The older [candidate trace](../build/stg1a-review-20261203/action-input/room3-pce-pad-II-candidate.json)
and [12-frame comparison](../build/stg1a-review-20261203/action-input/ii-buffer-vs-action-12-frames.png)
are retained as the investigation that exposed the unreliable IRQ-boundary
snapshot.

### Supplied Mednafen save inventory — 2026-12-03

I extracted all seven `.mcN` files from
`H:\mednafen-1.32.1-win64\mcs` with `tools/extract_state.py` and identified each
resident stage from its CDRAM `STG` block. These are useful gameplay references
for the later campaign work, but none is a STG1A save:

| Mednafen slot | PCE block | Extracted directory |
|---|---|---|
| `.mc0`, `.mc1` | STG2A | `build/mednafen-mcs/slot0`, `slot1` |
| `.mc2` | STG2C | `build/mednafen-mcs/slot2` |
| `.mc3`, `.mc9` | STG4A | `build/mednafen-mcs/slot3`, `slot9` |
| `.mc4`, `.mc5` | STG3A | `build/mednafen-mcs/slot4`, `slot5` |

The corrected path `H:\mednafen-1.32.1-win64\mcs` contains seven later-stage
states but no active STG1A gameplay save. Continue with source-level PCE frame
traces for STG1A; reuse those later-stage states in PCE campaign order after
STG1A is closed.

### STG1A area-2 event palette baseline before Type 17 sequence — 2026-12-03

Type 17 uses four Mega Drive palette-line layers. Type 16 uses one palette line
per 32×32 sprite chunk. The combined allocation uses six CRAM entries that are
not referenced by the area-2 BAT/HUD or player: Type 17 uses line-0 slots 14–15
and line-2 slot 15; Type 16 uses line-3 slots 11–13. The room still uses the
same 64-entry CRAM, and every background/player-referenced palette word stays
unchanged.

That earlier pack matched 79.89% of Type 17's 567 opaque pixels in its initial
pose and 68.03% of Type 16's 19,875 opaque frame pixels (mean absolute RGB
errors 2.571/255 and 8.382/255). The initial Type 17 pose used 96 tiles
(3,072 bytes); Type 16 used 432 tiles (13,824 bytes). The then-current 528-tile
event block spanned VDP tile IDs 837–1364; the expanded sequence45 pack is
documented at the end of this file.

In area 3, Type 22 now maps all 2,919 opaque pixels to exact RGB colors. Four
otherwise unused CRAM entries on line 0 (slots 2, 4, 5 and 6) hold its missing
colors; Types 19 and 20 remain exact on line 3, and the player/background slots
are preserved. The extracted event sprite pack uses 398 tiles and remains on
disk for future interactive behavior. The auto-script instead uses its
independent 112-tile BAT atlas at 837 and 160-tile sprite atlas at 949. Its 23
maps and 10 sprite patches compare exactly against all 1,027 PCE updates:
58,892,288 overlap pixels, zero color mismatches. The [area-2 comparison](../build/stg1a-review-20261203/palette-line-layers-v2/room1_frame_comparison.png),
[area-3 event comparison](../build/stg1a-review-20261203/palette-line-layers-v2/room2_frame_comparison.png),
[script comparison](../build/stg1a-review-20261203/full-frames/room2/script-comparison/frame-comparison.png)
and [slot/report audit](../build/stg1a-review-20261203/palette-line-layers-v2/report.json)
show these results. The script packer now copies the one shared tile into the
script atlas instead of depending on the unloaded event blob.

The latest 320×240 EU/PAL build used:

```powershell
.\tools\build_megacd.ps1 -Region EU -Video PAL -OutputName valis3-stage1a-palette-layers-vram-atlas-pal.iso
```

It produced [`valis3-stage1a-palette-layers-vram-atlas-pal.iso`](../build/valis3-stage1a-palette-layers-vram-atlas-pal.iso)
(3,203,072 bytes). This is an asset comparison and successful compile only;
the ISO still needs a Mega CD runtime check. The configured emulator lacks an
EU BIOS, and the supplied saves contain no active STG1A gameplay state.

### STG1A area-2 fall: frame-by-frame source comparison — 2026-12-03

With no active STG1A save, I ran 108 complete `$42D8` source updates from the
static state using synthetic PCE RIGHT (`$23=$20`). The probe now has a
background-only mode so sprite timing does not contaminate the map comparison.
Every PCE 256×224 playfield was compared with the current Mega Drive room-1 map
rendered at 320×240; the 256×224 overlap has zero RGB mismatches across
6,193,152 pixels. This is a software render comparison, not a Mega CD emulator
capture. The [108-frame report](../build/stg1a-review-20261203/room1-interaction/frame-comparison/mega-drive-software/report.json)
and [selected-frame montage](../build/stg1a-review-20261203/room1-interaction/frame-comparison/mega-drive-software/frame-comparison.png)
show the result.

The same source trace advances the room index from area 2 (`1`) to area 3 (`2`)
at update 108 when player Y reaches 368 pixels. That matches the existing
`STAGE1A_ROOM1_EXIT_Y` transition in `stage1a_state.c`. The PCE controller
routine at `$46E4` copies `$222D` to `$22`; the area-4 action branch at `$487C`
tests bit 1 of `$22`. The later write-level poll trace below confirms PCE II
writes `$02` to the consumed first slot. Hit/damage and enemy response remain
unverified.

The frame comparison covers the playfield only. Actor poses, event SAT
visibility/animation, collision and damage, and the Mega CD runtime handoff
remain separate work. The new `--background-only` and `--no-hud` options keep
future PCE-to-Mega Drive room comparisons explicit about what is being
measured.

## Adding a new stage from a save state

1. Put the Mednafen `.mcX` state in the repository root (or in `states/`).
2. Extract it:

```
python3 tools/extract_state.py "STATE.mcX" build/state_NAME
```

   `summary.json` shows the `STG` block found in CDRAM, the BAT scroll and the
   palette set.
3. Pack BAT windows from the state — arguments give the top row of each crop.
   The default is 32×24 cells; use `--width 40 --height 32` for the current
   STG1A PAL plane, of which 30 rows are visible.

```
python3 tools/pack_state_window.py "STATE.mcX" stageN_state ROW0 ROW1
```

   Row and column coordinates wrap around the 64x64 BAT. Prefix the first row
   with `1000+COL0` to choose the starting column. For STG2B the forest is in
   the upper-left, so `0 8` was used. For STG2A the stage is the lower half,
   so `32 40` was used. For the second capture
   set `0 8 16 24` was used; these 24-row crops overlap, and their order is
   not verified as a sequence of consecutive screens. Use `--columns C0,C1`
   to choose a separate BAT column for each packed screen.
4. Add `game/src/stageN_state.c` + `stageN_state_res.s` (copy the Stage 3A
   files and change the resource prefix, `STAGE_SCREENS`, `STAGE_TILES` and
   `PLAYER_TILE` to the packer's JSON values).
5. Register the module in `shared.h` / `spx.c` and add the makefile target.
6. Rebuild: `tools/build_megacd.ps1` -> `tools/mcd_make_disc.py` ->
   `tools/verify_all.py`.

Note: `tools/verify_all.py` cross-checks `STAGE_SCREENS` / `STAGE_TILES` in
the module against the packed JSON, so a wrong tile count fails the build
instead of shipping broken art.

## Title screen selector

Use UP/DOWN to choose START or CONTINUE. On START, LEFT/RIGHT selects one of
the experimental scenes; START or A/B/C confirms. CONTINUE opens the most
recently saved scene and position. The save is kept in the Mega CD backup
RAM. Without a valid save the
menu shows `NO SAVE`; if saving fails it shows `SAVE ERR` and a second
confirmation starts the scene without saving. The program never formats BRAM
or overwrites an unrecognized save file.

While in a scene, use LEFT/RIGHT to move, B to jump, A/C to attack, and START
to save the current world-space position and return to the title. Defeat both
prototype enemies and reach the scene exit to advance automatically. The
sequence remains STAGE2 -> STAGE2A2 -> STAGE2B -> STAGE2C -> STG2BOSS -> STAGE3A -> STAGE2; each
transition checkpoints the next scene's spawn, so CONTINUE resumes there.
STAGE2CG and STAGE2CB are optional sixth and seventh menu options outside that
loop; both exits lead to STAGE3A.
This control mapping adapts the existing port: the Genesis manual describes
B as attack and A as character change, and those original character and
weapon mechanics are not implemented here. After restart, CONTINUE restores
the saved position with velocity reset. An older scene-only save opens at the
scene spawn and is upgraded when a position is saved. The two alternating
project-owned BRAM slots use a checksum and preserve the previous valid save
if an update cannot be completed.

| Selection | Module | Scene |
|-----------|--------|-------|
| 1 | `STAGE2.MMD` | STG2A opening (sea and cliff) |
| 2 | `STAGE2A2.MMD` | STG2A room 2 (sea cliffs and tower) |
| 3 | `STAGE2B.MMD` | STG2B forest |
| 4 | `STAGE2C.MMD` | STG2C blue brick dungeon |
| 5 | `STAGE3A.MMD` | STG3A ice castle |
| 6 | `STAGE2CG.MMD` | STG2C green landscape (single captured window) |
| 7 | `STAGE2CB.MMD` | STG2C blue-and-gold corridor (single captured window) |
| 8 | `STAGE4A.MMD` | Local graveyard with combat (save ID 10) |
| 9 | `STAGE1A.MMD` | Imported shrine (save ID 11) |
| 10 | `STAGE4AX.MMD` | Alternate two-window graveyard (save ID 12) |
| 11 | `STG2BOSS.MMD` | Captured STG2C dungeon boss (save ID 20) |
| 12 | `STAGE1.MMD` | CITY (default selection) |

The green room and the corridor retain save IDs 8 and 9. The new entries support horizontal movement and START/CONTINUE position checkpoints. The shrine uses `--pal build/stg_extract/STG1A_pal.bin:0x64` in place of the faded capture palette. See [the disc inventory](iso-stage-inventory.md) for the source blocks.

## STG2A opening art

`tools/pack_stage_state.py` uses the root `.mc0` and the seaside `states/…mc1`. The first state's embedded 288×232 Mednafen preview identifies the raster split: in the 256×224 view, HUD rows 17–21 precede landscape row 39. The port draws the HUD on the fixed plane and scrolls the landscape on the other. The HP segments track combat health; the remaining HUD indicators depict the captured frame.

The player uses VRAM and four frame descriptors from the opening capture, with two walking poses and a sword pose. The two prototype patrols use a knight assembled from the seaside state's sprite table. Their encounter begins when the player moves right. The platform layout beyond the captured window and the fight are adaptations. Save ID 3 and existing world coordinates are preserved.

## STG4A emulator check (2026-11-15)

With Genesis Plus GX and the US Sega CD BIOS, the rebuilt `build/valis3.iso`
(SHA-256 `bcd0417e386f5ed09115258fbefb37150b21fd156b97ae6a4b33c6fb51fd7c19`)
loaded selection 8. At spawn the player was `(32,128)`, rose to `y=109` after
a jump and landed at `y=128`. Moving left reached `(16,128)` and returning
to the title then choosing CONTINUE restored that position in the same session
and after a core restart. An automated combat run defeated both prototype
enemies and transitioned from scene 10 to scene 5 (STG3A). Screenshots and
RAM captures are under `build/stg4a_runtime_fixed/`, with combat events under
`build/stg4a_combat_check/`.

The initial run revealed that using tile zero to clear planes could show stage
pixels, because tile zero is part of this captured tileset. STG4A now loads a
separate blank tile for clearing, and the attack sprite uses palette line 3
where its colors are reserved. The scene still covers only one captured window;
actor animation, collision, enemy behavior and exit remain prototypes. Hardware has not
been checked.

The STG4A scene now uses original captured PCE player and knight frames; provenance, color reduction, static animation, and emulator checks are recorded in `game/res/gfx/stage4a_capture_notes.md`.

The STG4A prototype now uses the skull frames and 5/5 update sequence from its own `.mc9` tables in place of the earlier STG3A knight. Its palette and gameplay remain provisional; see `game/res/gfx/stage4a_capture_notes.md`.

STG4A now includes a skull and a skull-column using frames and durations from its `.mc9` tables. Palette assignment and object behaviors remain approximations; see `game/res/gfx/stage4a_capture_notes.md`.

## Coast and forest after the opening

Run `py -3 tools/pack_phase2_rooms.py` to extract the two 256x224 playfields.
Both saves display BAT rows 49�53 for the HUD and rows 7�29 underneath. The
coast uses the lance wielder from the seaside save, with four frames. The
forest uses the red-outlined figure from the forest save, with three frames.
Each room preserves the two actor palettes and fits the remaining background
colors into the four shared Mega Drive palette lines. The patrol, damage and
exit rules are port gameplay. Defeating the resident enemy unlocks the right
edge. The coast leads to the forest, which leads to the blue dungeon.

All four phase-2 rooms explicitly start the original coast recording (PCE
track 40, disc track 24). `test_stage_combat_integration.py` drives the full
coast → seaside → forest → dungeon → boss → ice-castle → coast chain, defeats
every prototype enemy and the dungeon boss, and passes the hardware palette
and BRAM checks.

`tools/pack_phase2_wide.py` expands the seaside and forest from one screen to
two 256-pixel screens (64x28 cells) using the captured BAT: STG2A2 uses
captured windows at rows 7 and 20, STG2B at rows 0 and 8. The module switches
the whole captured window when the player crosses x=256; the world floor and
patrol table span both screens. STG2B now starts at x=32 on screen 0, crosses
x=256 and reaches the exit at x=488. The combat test observes the seaside at
x=256/404 and the forest at x=32 then x=488, so both maps are exercised.

STAGE2 (coast) and STAGE2C (dungeon) use a continuous floor and per-screen
enemy sets: the normal route starts at screen 0, crosses all four 256-pixel
screens and only then reaches the 992-pixel exit. The combat test records the
player at x=948 in STAGE2 and x=958 in STAGE2C before the transition. The
captured BAT does not contain a second horizontal playfield to the right of
the visible window (columns 32-63 are blank/HUD), so the added STG2A2/2B
screen is a different captured vertical window, not a contiguous retail room.

## Stage 2 slide

`stage_physics.h` implements the PCE slide for every module that uses the
shared movement code (STAGE2, STAGE2A2, STAGE2B, STAGE2C, the optional
STAGE2CB/2CG rooms, STAGE3A and the dungeon boss). DOWN + B on the ground
starts an 18-frame slide at three pixels per frame, twice as fast as walking,
and the jump input is suppressed. During the slide the body is lowered:
enemy contact is ignored and each enemy loses one hit point per slide
(`stage_combat_slide_damage`); the boss takes one slide hit as well. Entry uses
the original PCM jump bank and damage uses the original hit bank. Normal
control returns when the timer reaches zero.

Evidence: `tools/test_stage_slide_integration.py` walks toward the captured
STAGE2A2 lance enemy and slides through it:

```text
before  player x=128 hp=3  enemy hp=2 slide=0
sliding player x=152 hp=3  enemy hp=1 slide=10
after   player x=182 hp=3  enemy hp=1 slide=0
PASS: DOWN+B slide crosses the STAGE2A2 enemy with damage and no contact
```

`tools/test_stage_physics_integration.py` also verifies that DOWN + B starts a
grounded slide instead of a jump, covers at least 40 pixels and ends grounded.
The room-by-room PCE comparison, captured enemy inventory and remaining asset
gaps are in `docs/stage2-comparison.md`.

## STG2C captured actors

`tools/pack_stage2c_actors.py` replaces the dungeon's 16x16 placeholder actors
with frames from the same `.mc2` state used for the background:

* four player poses from CDRAM descriptors `$865c`, `$8667`, `$8672` and
  `$868d`, packed into 64x48 frames;
* two fire patrol poses from `$89b8` and `$89bd`, packed into 48x64 frames;
* the original 8x8 HUD heart recoloured into the captured player palette.

MD palette line 3 is the exact PCE sprite palette 5. The dungeon background
keeps exact colors on lines 0-2; the twelve background tiles that used line 3
move to their nearest line-0/1/2 colors (318 of 196,608 background pixels,
about 0.16%). Line 2 keeps two unused slots for the fire's bright yellow and
white, and the remaining fire shades use the closest warm slots.

`tools/test_stage2c_palette.py` regenerates the complete pack and compares
every tile, map, palette and actor byte with the committed assets, and checks
each captured player/fire frame against its PCE descriptor list.
`tools/test_stage2c_actors_integration.py` selects STAGE2C from the title and
compares the live screenshot with those frames:

```text
player 100 50 facing 1 camera 0 sprite 92 18
sprite pixels 539 matched 539 worst 17 colors 15
enemy 0 candidates [(221, 401, 0, 150, 2), (401, 401, 1, 151, 2)]
enemy 1 candidates [(221, 401, 0, 210, 2), (401, 401, 1, 211, 2)]
PASS: STAGE2C draws the captured PCE player frame in game
```

The adjacent enemy candidate reflects the video buffer being one patrol step
ahead of the post-frame RAM; the chosen position matches all 401 fire pixels
for both enemies. The optional STAGE2CB and STAGE2CG menu scenes are outside
the normal route and still use the small placeholder actor.

## Dungeon boss

`STG2BOSS.MMD` is one LEFT from CITY on the title menu and is also the normal
exit from STAGE2C. It uses the one-screen corridor from the root `.mc3` and
the captured STG2A player frames. `tools/pack_stage2_boss.py` reads the other
capture (`states/.mc3`) to assemble the blue-robed figure's four pieces into
one 48×64 pose and extract the 16×16 flame. Their original colors occupy
spare corridor palette slots; the player keeps line 3. The boss has 16 hit points,
floats between x=160 and x=208, fires projectiles and keeps its remaining hit
points across player retries. The scene plays the PCE encounter conversation
(track 23) for 17 seconds and then repeats the PCE boss track (track 27).
`tools/test_stage2_boss_integration.py` selects it, lands sixteen sword hits
and verifies the transition to STAGE3A; `test_stage_combat_integration.py`
reaches it through STAGE2C and records the sequence `3, 7, 4, 6, 20, 5, 3`.

The original PCM effects and the replaced HUD item icons are documented in
[audio-effects.md](audio-effects.md).

## Genesis city on START

CITY is the default selection. Save ID 2 stores the city in STAGE1.MMD. The
existing numbered selectors retain their IDs. The route follows the Japanese
cartridge through the residential street, rooftop encounter, descent to the
sword and first rooftop fight. The later roofs lead to the voiced boss encounter.
After victory the PCE rescue movie leads to STG2A. The rooftop edge heights are read from
the cartridge foreground map. B jumps and A or C swings the sword after the
transformation. START saves the current world position and opens the title.

To recreate the artwork, use `tools/capture_genesis_city.py` with the Japanese
ROM and the Genesis Plus GX core, then pass its output directory to
`tools/pack_genesis_city.py`. The packer keeps both planes, the fixed HUD,
the four CRAM lines and the linked sprite pieces for the player, the encounter
and combat. The port controls the encounter timing, leaper movement and damage.

## STG1A area 2: Type 16 asset and runtime — 3 Dec 2026

The complete PCE loop `$42D8` creates object type 16 in object-array slot 22 on
source update 2. The live record is state `$03`, animation `$2E`, class `$D0`,
frame `$6F`, at world position `(2296,144)`. Its 12 animation steps each last 10
source updates; the 108-update RIGHT trace shows changes at updates 2, 11, 21,
31, 41, 51, 61, 71, 81, 91 and 101. The object stays at the same world
position in that trace. This identifies its rendered animation, not its name,
AI, collision or damage behavior.

`tools/extract_stg1a_event_objects.py` now extracts its nine unique art frames.
The frame decoder sizes its scratch canvas from the PCE SAT descriptors, which
prevents the upper parts at Y offsets down to `-$42` from being clipped. The
source SAT has four components per frame. Its descriptor layout is exact when
anchored at `(246,138)`; this differs from the raw object-coordinate estimate
`(248,136)`. The [PCE source and 320×240 Mega Drive software scene](../build/stg1a-review-20261203/event-objects/runtime-scenes-type16/room1_pce_vs_md_scene.png)
and [SAT/frame report](../build/stg1a-review-20261203/event-objects/runtime-scenes-type16/report.json)
record the comparison. This is a software asset render, not a Mega CD emulator
capture.

The 64-entry CRAM pack adapts event chunks across the room's available palette
lines. After adding Type 17's timed animation, the room-1 event block uses 960
tiles at IDs 837–1796: 528 for Type 17 and 432 for Type 16. It stays below the
2048-pattern VRAM limit; the action sprites at 1055 load in area 4, where the
area-2 block is absent. The current report gives 68.03% exact RGB pixels for
Type 16 (8.383 mean absolute RGB error on an 8-bit channel scale) and 75.35%
for all packed Type 17 frames (MAE 3.44). The room background remains exact in
the software scene render. See the [current palette/tile report](../build/stg1a-review-20261203/event-objects/md-adaptation-type17-transition/report.json)
and [frame comparison](../build/stg1a-review-20261203/event-objects/md-adaptation-type17-transition/room1_frame_comparison.png).

`game/src/stage1a_state.c` now delays Type 16 until the second room update,
plays the PCE frame durations, uses the SAT-derived anchor and reverses the
32-pixel chunks when the source horizontal flip is set. The EU/PAL image
[`build/valis3-stage1a-type16-pal.iso`](../build/valis3-stage1a-type16-pal.iso)
compiled successfully at 3,217,408 bytes. Running it on an EU BIOS is still
pending. STG1A also remains incomplete: verified collision/damage behavior
and the handoff to STG2A are not established. The physical PCE II action
mapping was confirmed by the later write-level probe.
The local Mednafen saves are later-stage states, so the source comparison still
starts from the static STG1A state with synthetic input.

## STG1A area 2: Type 17 transition and expanded asset pack — 3 Dec 2026

The full PCE frame wrapper `$42D8` was run for 108 updates from the static
STG1A save with neutral input and with synthetic RIGHT. Both traces switch
Type 17 in slot 23 at update 87: its animation changes from `$2C`/frame 101 to
`$2D`/frame 102, and its world coordinates are copied from Type 16 in slot 22.
The animation table `$B25C` advances through 12 frames at 10 source updates
per frame; the standalone source stepper matches that table. At update 108 the
source record is at frame 110. These observations establish a timed state
change in this trace, not the object's identity, AI, hitbox or damage behavior.
Traces are under
`../build/stg1a-review-20261203/event-objects/type17-sat-trace/`.

`tools/extract_stg1a_event_objects.py` and
`tools/pack_stg1a_event_objects_md.py` now include the initial Type 17 pose and
all unique frames from animation 45. Area 2 uses 960 event tiles at IDs
837–1796: 528 Type 17 tiles and 432 Type 16 tiles, for 1,797 patterns total
including the 837-pattern base atlas. That stays below the VDP's 2,048-pattern
limit. The target remains 320×240 H40/V30 with four 16-color CRAM lines (64
entries); assets are chunked to Mega Drive sprite sizes. Type 17 maps 3,784 of
5,022 opaque pixels to exact RGB (75.35%, mean absolute RGB error 3.44/255);
Type 16 maps 68.03% exactly (MAE 8.383/255). The frame and palette report is
`../build/stg1a-review-20261203/event-objects/md-adaptation-type17-transition/report.json`.

The first SAT audit exposed a harness bug: `$D4B0` is the PCE routine that
resets the software SAT cursor/page and initializes `$309A` to 64; `$D4BE`
consumes that per-frame sprite budget. The synthetic replay only cleared the
SAT pointer, so it ran out of sprites after update 8. `call_source_frame` now
runs the original `$D4B0` before each synthetic `$42D8` update. The full wrapper
emits nine SAT entries at both updates 2 and 87; all four Type 16 and both Type
17 components match the source descriptors, patterns and screen positions. The corrected
[update-2 audit](../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update2/report.json)
and [update-87 audit](../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update87/report.json)
keep wrapper output separate from manual per-object draws.

The 87-update trace also reveals Type 16's motion, which is invisible in its
static world-coordinate arrays. Its SAT anchor travels from `(246,138)` at
update 2 to `(119,200)` at update 87. The source velocity fields are Q4:
horizontal `-24/16` pixels per update and vertical `31/16`, with vertical
velocity dropping by one every two updates until it reaches zero. At update
87 the velocity switches to horizontal `40/16` and vertical `-24/16`; the
horizontal velocity then drops by one every two updates. Type 17 changes to
animation 45/frame 102 and takes Type 16's pre-move position `(120,200)` on
update 87; from update 88 it follows Type 16 one update behind. At update 120
their SAT anchors are `(184,150)` and `(183,152)`. The full wrapper and
per-frame SAT extraction were compared through update 120.

`game/src/stage1a_state.c` now integrates those Q4 velocities, preserves
fractional position, switches the motion vector at update 87 and makes Type 17
follow one update behind. This replaces the earlier static Type 16 anchor and
copies the source's visible transition. The [corrected scene comparison](../build/stg1a-review-20261203/event-objects/runtime-scenes-type17-sat-audit/budget-restored-update87/room1_pce_vs_md_scene.png)
shows the PCE render beside the 320×240 Mega Drive adaptation. The generated
scene is still an offline comparison, not a Mega CD capture.

The EU/PAL image
[`build/valis3-stage1a-event-motion-20261203.iso`](../build/valis3-stage1a-event-motion-20261203.iso)
compiled successfully at 3,235,840 bytes. It has not been run in an EU BIOS,
and the generated scene is not a Mega CD capture. Continue STG1A by verifying
the Type 16/17 motion, collision/damage and the area-4 → STG2A handoff in a
compatible runtime. The physical PCE II action mapping is recorded above.
After STG1A, follow the PCE order: STG2A, STG2B, STG2C,
STG3A, STG3B, STG4A, STG4B, STG4C and STG5A.

## STG1A area-4 action cadence correction — 3 Dec 2026

I replayed 30 complete `$42D8` updates from the static STG1A save with a
one-update PCE II edge (`$22=$02`) and no held input. The System Card poll trace
maps physical PCE II to this edge. The action state remains active through
source update 23 and returns to the prior pose on update 24. Repeating the
trace while holding PCE II produced identical SAT descriptors and player
action state across those 23 updates, so the action does not require a held
button. The trace is source reconstruction from a static save, not a gameplay
movie.

The frame-by-frame PCE-to-Mega Drive software comparison covers all 23 updates
at the 256×224 common crop. Updates 1–7 have 225 differing pixels each;
updates 8–23 have 99 each, for 99.76% exact pixels across 1,318,912 samples.
The recurring 99-pixel difference is in the `pattern962` SAT rectangle;
updates 1–7 add 126 attack-sprite pixels. Palette 8 uses the CDRAM source
table as a visual candidate, so this remains a software comparison rather
than hardware color validation. The [23-frame comparison](../build/stg1a-review-20261203/action-frame-audit/md/action-frame-comparison.png),
[machine-readable report](../build/stg1a-review-20261203/action-frame-audit/md/action-frame-comparison.json),
and [PCE source trace](../build/stg1a-review-20261203/action-frame-audit/pce-ii-edge-only-trace.json)
are preserved under `build/stg1a-review-20261203/action-frame-audit/`.

`tools/pack_stg1a_action.py` now packs selected source-update ranges and reads
their matching PCE render directories. The combined game asset uses 16 unique
sprite patterns, 131 frame entries and 140 8×8 tiles at IDs 1055–1194, below
the 2,048-pattern VDP limit. `stage1a_state.c` plays both source sequences and
keeps the separate `pattern962` actor visible throughout, matching the PCE SAT
trace. The action tiles are loaded only in area 4 and reuse area-specific VRAM.

The `$2390` counter advances during neutral play: it is 1 at update 1 and
saturates at 43 by updates 43–44. A separate RUN edge while DOWN is held at
update 45 resets `$2390`, sets `$2398=32`, `$24B9=24` and `$243C=9`, then moves
the player 2 pixels per source update through update 76. Update 77 clears
`$2398` and returns to normal movement. The physical System Card poll reports
RUN+DOWN as `$48`; pressing RUN after DOWN is held produces new-press `$08` and
held `$40`. A trace without any earlier PCE II action and a paired trace with
PCE II produced the same RUN+DOWN result. The dash is independent of the
visual PCE II action.

The Mega Drive adaptation dashes along the current facing direction. A PCE
trace now confirms the left-facing case too: after turning left, RUN+DOWN starts
at update 45 and moves X from 53 to 51, then left by 2 pixels per update until
the wall clamps X at 16. The source dash window lasts through update 76 and
ends on 77. The left SAT uses the same action pattern IDs as the right sequence
with horizontal flip set; the MD sprite list applies `flip` to placement and
sprite direction.

The existing room-2 script trace holds `$2390=0` through all 1,027 updates and
the transition into area 4. The port therefore starts the 43-update cooldown
at zero when room 3 loads, matching that observed route
([source trace](../build/stg1a-review-20261203/outer-loop/room2-script-1027-with-frames.json)).

`game/src/stage1a_state.c` maps MD A/C to the 23-update PCE II sequence and MD
Start+Down to the independent 32-update dash after the 43-update cooldown. The
implementation advances 2 pixels per source update, uses the PCE dash poses,
and resumes source-like friction after update 32. Start by itself retains the
existing save/menu behavior.

The PCE-to-Mega Drive software comparison covers all 55 source frames at the
256×224 common crop: 23 PCE II frames and 32 RUN+DOWN frames. PCE II has 3,159
different pixels of 1,318,912 (99.76% exact); RUN+DOWN has 3,168 of 1,835,008
(99.83% exact). Across 3,153,920 pixels, 99.80% match exactly against the
generated PCE reference images. There are 99 differences per frame in the
fixed `pattern962` SAT rectangle (x=240–255, y=152–167); the first seven PCE II
frames add 126 differences around the attack sprites. The PCE images use the
game color table at CDRAM `$A264`; palettes 5 and 6 match saved VCE CRAM, while
the target adapts `pattern962` from the source sprite palette at `$A564` to MD
line 0. The PCE VCE palette 8 remained zero through 30 source updates, so this
source-table remap is a visual candidate rather than a hardware color
validation. The [combined
55-frame comparison](../build/stg1a-review-20261203/action-frame-audit/md-combined/action-frame-comparison.png),
[machine-readable report](../build/stg1a-review-20261203/action-frame-audit/md-combined/action-frame-comparison.json),
[PCE II source trace](../build/stg1a-review-20261203/action-frame-audit/pce-ii-edge-only-trace.json)
and [RUN+DOWN source trace](../build/stg1a-review-20261203/action-frame-audit/pce-run-down-no-ii-trace.json)
are preserved under `build/stg1a-review-20261203/action-frame-audit/`.

### STG1A palette-8 source-table remap — 3 Dec 2026

I captured PCE VCE and VRAM after updates 1, 7, 23, 24 and 30 of the complete
area-4 `$42D8` wrapper, with a one-update PCE II edge at update 1. VCE palette
8 stayed zero throughout. Sprite palettes 5 and 6 stayed unchanged and match
their CDRAM sprite-table entries word for word. The nonzero palette-8 data for
`pattern962` is present at CDRAM `$A564` and matches the retail palette block.
Source colors are known even though the live VCE transfer was not captured.

`tools/pack_stg1a_action.py` now uses that stored palette as a visual candidate
for `pattern962`; the generated MD actor uses palette line 0. The existing
line already belongs to the room's 64-color CRAM, so this does not add colors
or change the background palette. 34.87% of opaque `pattern962` pixels match
exact RGB against the room palette. This mapping is still provisional because
the PCE VCE palette was not loaded in the source trace.

The regenerated 55-frame comparison has 6,327 different pixels out of
3,153,920 (99.80% exact), down from 8,142. `pattern962` contributes 99
different pixels per frame; the first seven attack frames add 126 each. The
EU/PAL image
[`build/valis3-stage1a-palette8-pal.iso`](../build/valis3-stage1a-palette8-pal.iso)
compiled successfully at 3,272,704 bytes. Runtime playback remains pending
because the EU Mega CD BIOS is unavailable. VCE/VRAM snapshots, source trace,
frame comparison and manifest are preserved under
`build/stg1a-review-20261203/action-frame-audit/cram-audit/` and
`build/stg1a-review-20261203/action-frame-audit/md-combined/`.

### STG1A left-facing RUN+DOWN trace — 3 Dec 2026

The full PCE `$42D8` wrapper was run from the static save in area 4. The player
moved right through update 30, turned left through update 40, then pressed RUN
while holding DOWN at update 45. `$2390` reached its 43-update cooldown;
`$2398` opened at 32, and X changed from 53 to 51 at update 45 and by −2 pixels
per update until the wall stopped it at X=16. The dash window ended on update
77, matching the right-facing 32-update sequence.

The left SAT uses the same action patterns (688, 664, 840, 836) as the right
dash, with horizontal flip set. The current MD assets keep the right-facing
pixels and `stage1a_draw_action_sprites` mirrors positions and sets the VDP
sprite H-flip from `flip`. A 32-frame left-facing software comparison has 99
different pixels per frame (99.83% exact); all remaining differences are in
the provisional `pattern962` palette mapping. This is an offline comparison,
not a Mega CD capture. Trace, rendered PCE frames and comparison are under
`build/stg1a-review-20261203/action-frame-audit/left-run-down/`.

The EU/PAL build
[`build/valis3-stage1a-rundown-20261203.iso`](../build/valis3-stage1a-rundown-20261203.iso)
compiled successfully at 3,237,888 bytes. It has not been run because an EU
Mega CD BIOS is unavailable. The source generic enemy-overlap path checks
`$2398` and calls `$C795` with damage 3; otherwise the player-hit path uses
`$C728`. No active STG1A enemy was present in the supplied saves, so enemy
identity, hitbox overlap, HP change and player damage remain unverified.

The next STG1A work is to connect this source-timed collision window to a
verified stage enemy and its hitbox, then verify the area-4 → STG2A handoff and
the EU/PAL build in a compatible Mega CD runtime. Later PCE stages remain in
disc order: STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C and STG5A.

### STG1A area-2 contact probe — 3 Dec 2026

With no active STG1A gameplay save available, I ran the complete PCE `$42D8`
frame wrapper from the static save in area 2 (room index 1), holding right.
At source update 63, the player and the rendered Type 17 object were both at
world `(2168, 208)`. I replayed the approach with one-update PCE I (`$22=$01`)
and PCE II (`$22=$02`) edges at that update; a separate II edge at update 58
was also captured. The input buffer recorded each edge, but the traces showed
no change from baseline in player position, player action state `$243C`, HP
`$238D` (24 throughout), Type 17 state/animation/frame (0/44/101), or SAT.

This does not establish the object's identity or hitbox, nor prove the absence
of collision behavior in a live playthrough: the probe began from a static save
and supplied synthetic input. The traces are in
`build/stg1a-review-20261203/area2-type17-contact/`. STG1A still needs an
active-gameplay capture or a source collision trace for a verified enemy actor
before enemy damage and response can be ported with confidence. The later
event-object collision audit below shows that Type 16/17 are excluded by the
source collision flags, so they are not evidence for STG1A enemy combat.

As a control, I repeated the contact approach while holding right through
update 62, then released before update 63 and tested no press, PCE I and PCE II.
All three traces have the same X positions (2168, 2169, 2170), HP 24, `$243C`
153, and Type 17 state 0 / animation 44 / frame 101 over updates 62–64. The
release-control traces are `right-release-baseline.json`,
`right-release-i-at-63.json` and `right-release-ii-at-63.json` in the same
directory. This narrows the result to no observable attack or contact response
in this synthetic setup; it still does not verify a hitbox.

The RUN+DOWN dash sets its retained horizontal velocity from the current facing
direction, so post-dash friction follows the dash direction. Source traces now
verify +2 pixels/update facing right and −2 facing left until the left wall. A
fresh EU/PAL build succeeded at
[`build/valis3-stage1a-contact-audit-pal.iso`](../build/valis3-stage1a-contact-audit-pal.iso)
(3,237,888 bytes). Runtime verification remains pending because the EU Mega CD
BIOS is unavailable.

### STG1A event-actor collision filters — 3 Dec 2026

I disassembled the source collision path and ran `$C23C` against all five event
actors created for areas 2 and 3: Types 16, 17, 19, 20 and 22. Their live
`$23F2` values are `$D0`, `$D0`, `$50`, `$50` and `$54`; each has bit `$40` set.
The actor scan at `$C2A7` tests that bit and skips the actor. The dash damage
routine `$C795` tests mask `$41`, so the same actors are also ineligible for
the dash's three-point damage call. Their active flags (`$23D9`), animation
frames and per-actor timers were valid during the probe.

For each actor, I aligned the PCE player collision center with the actor's
source collision center and called the original routine once standing and once
with `$2398` set. I cleared the static save's global `$21 & $0C` gate so the
collision scan could run, and cleared player invulnerability/crouch bits; the
event class flags were left untouched. All 10 calls left player HP, actor HP,
contact timers and active flags unchanged. The saved trace records actor
coordinates, flags, diagnostic overrides and before/after state in
[`event-actor-contact.json`](../build/stg1a-review-20261203/collision/event-actor-contact.json);
the repeatable probe is [`probe_stg1a_event_collision.py`](../tools/probe_stg1a_event_collision.py).

This explains why the earlier area-2 approach trace was not a collision test:
the room's `$21=$08` flag makes `$C23C` return before scanning actors. Clearing
that gate still does not make these five scripted event actors collide or take
dash damage. It does not identify the actual STG1A enemy pool or establish its
hitbox. Next, trace a normal STG1A enemy spawn/record through `$C23C` and
`$C795`, then validate the area-4 → STG2A load and 50 Hz build in a compatible
Mega CD runtime. Later stages remain in PCE disc order.

### STG1A room-0 actor scan — 3 Dec 2026

Starting from the supplied STG1A static state, I ran the original room
initializer and complete `$42D8` dispatcher with held RIGHT. The scan checks
all 24 actor slots after every source update. At update 483, player position
`(752,208)` advances the room index from 0 to 1; no active actor appeared in
any scanned slot, HP stayed at 24, and the trace made no disc reads. This
confirms the first room's measured traversal has no active PCE actor records in
that route. It does not establish that every later room or the whole STG1A
module has no enemies.

The 483 per-update positions, room flags, actor lists and CPU-step counts are
preserved in
[`room0-right-to-exit.json`](../build/stg1a-review-20261203/actor-pool/room0-right-to-exit.json).
Reproduce with
`py -3 tools/probe_stg1a_actor_pool.py --updates 520`. The next source task is
to inventory the remaining STG1A enemy spawn path; the five known event actors
are explicitly filtered from generic contact/dash damage, and the first room
has no active actors in this trace.

### STG1A area 4 Type 2 combat — 4 Dec 2026

The PCE frame routine spawns Type 2 in slot 9 when the player reaches X=239.
The actor has 2 HP, contact damage 2, and a collision centre 12 pixels above
its anchor. A retreat from the exit ledge exposes the attack. In the contact
route, player HP goes from 24 to 22 and the damage timer starts at 90 source
updates. In the dash route, the original `$C23C` calls `$C795`, defeats the
enemy and leaves player HP at 24. These are original-code traces starting
from the local static save, with VBlank released by the harness and sound
calls bypassed. [Contact route](../build/stg1a-pal-combat-20261203/pce-natural-contact.json) ·
[Dash dispatch trace](../build/stg1a-pal-combat-20261203/pce-dash-dispatch.json)

The port applies the source centre offsets and inclusive whole-pixel bounds.
The combined horizontal bound is 15 pixels. The vertical bounds are 32
standing, 24 crouched, and 18 during a dash after releasing DOWN. On dash
activation with DOWN held, the PCE uses the crouched geometry. At the time of
these combat runs, the Mega CD encounter approximated flight with an original
marker; the newer source-art and motion integration is documented below.
Backing away from the exit before the countdown completes lets the encounter
continue, as observed in the PCE route.

The European BIOS on Genesis Plus GX ran at 49.701 fps. A standing approach
caused 24 → 22 HP and retained the 90-update damage timer. A controller-driven
START+DOWN dash defeated the normal 2 HP actor without costing player HP. An
isolated run set enemy HP to 20 immediately before the same input and measured
20 → 17. The existing area-4 transition and cold Continue checks still pass.
[PAL combat results](../build/stg1a-pal-combat-20261203/final-damage/combat.json) ·
[Transition regression](../build/stg1a-pal-combat-20261203/final-handoff/handoff.json)

### STG1A Type 2 source art and flight path — 4 Dec 2026

From the static STG1A save I ran 1,300 complete PCE `$42D8` updates with a
repeatable input route: RIGHT through update 141, LEFT through 180, then
neutral. The Type 2 first appears in slot 9 at update 141. Its five source
frames are four 32×24 images and one 32×32 image. The actor's Y coordinates
are stored relative to the measured 512-pixel PCE camera.

The source route shows the actor absent at update 717, reappearing at 718, then
again at 929. The 211 updates from 717–927 match the following 211 updates
from 928–1138 in position, frame, active flag and contact flag. The game now
plays the first approach and one measured cycle, then loops that verified
211-update segment. The table stores 787 source updates from 141–927 and
includes the one-update empty slot. The route is synthetic input from a static
save, not a Mednafen gameplay movie; the recorded path does not adapt its flight
to arbitrary player movement.

Frames 75–79 were packed into 164 Mega Drive tiles at IDs 1280–1443. Each
frame uses two or three transparent sprite overlays across palette lines 0–2,
so the room, HUD, player, actions and pickups retain the existing 64 CRAM
colors. The weighted software comparison is 25.32% exact against the stored
PCE CDRAM sprite table. The raw retail palette block matches every
nontransparent color in Type 2 palette 0; the supplied save's live VCE palette
0 is zero, so the actual runtime transfer is not directly observed. [PCE/MD frame atlas](../build/stg1a-review-20261203/type2-assets/atlas.png) ·
[packing and motion report](../build/stg1a-review-20261203/type2-assets/report.json) ·
[1,300-update source trace](../build/stg1a-review-20261203/actor-pool/type2-natural-encounter-1300.json)

`stage1a_state.c` loads and draws these tiles in area 4, replays the source
frame/position/contact table and synchronizes combat HP with the pickup system.
The full EU/PAL disc compiled to
[`valis3-stg1a-type2-20261204b.iso`](../build/valis3-stg1a-type2-20261204b.iso)
(3,287,040 bytes). At the time this note was written, the new enemy-art route
had not been run. Current-source PAL captures now show the Type 2 frame-79 pose
in gameplay; the exact source-color transfer and remaining event behavior are
tracked in the latest validation section below.

### STG1A PCE II action against Type 2 — 4 Dec 2026

The initial approach left Valis facing left with Type 2 on her right. In that
route, PCE II and the neutral control both left the enemy at 2 HP and Valis
lost 2 HP by contact. Turning Valis to face Type 2 before the same action
produced a hit. `$C41C` scans the projectile, `$C446` tests overlap, and `$C4F3`
calls `$C795` when the wave connects. At update 317, contact and the projectile
hit occurred in the same update with the dash timer at zero. [Away-facing run](../build/stg1a-review-20261203/collision/type2-pce-ii-action.json) · [PCE damage call](../build/stg1a-pce-ii-pal-20261204/pce-timed-hit.json)

With the observed STG1A Valis weapon, the fast wave deals 2 damage and lasts
7 source updates. The charged wave deals 3 and lasts 23. Both advance 2 pixels
per source update. The measured hit box adds the wave's 2×22 radii to the
enemy's 12×10 radii. The port launches and draws the wave from its own world
coordinates and uses the same 43-update charge threshold for readiness.
[PCE attack geometry and charge](../build/stg1a-pce-ii-pal-20261204/pce-shot-geometry.json)

The European Mega CD disc ran at 49.701 fps in Genesis Plus GX. A and C
defeated the normal 2 HP Type 2. With enemy HP set to 20 to measure damage,
the charged wave left 17 and the fast wave left 18. The away-facing control
left Type 2 at 2 HP. The dash, UP+C fire spell and STG2A Continue checks also
passed. [Charged PAL run](../build/stg1a-pce-ii-pal-20261204/charged-measure/action.json) · [Fast PAL run](../build/stg1a-pce-ii-pal-20261204/quick-measure/action.json) · [Reproducible PAL test](../tools/test_stage1a_pal_pce_ii.py)

### Initial current-source PAL capture and diagnosis — 4 Dec 2026

The current `game/` tree compiled as EU/PAL in a temporary source copy at
`build/stg1a-pal-runtime-20261204/game-current/valis3.iso` (3,287,040 bytes,
SHA-256 `F94FA44EC300B24FDBD8AD6DE03C32E8A9CE10EE1A2D088D907C7F62C6C10413`).
This hash differs from the earlier `valis3-stg1a-type2-20261204b.iso`; it was a
temporary diagnostic build, superseded by the official-script ISO recorded
below. The test used the EU
BIOS in `build/campaign-save-pal-20261203/system/` and Genesis Plus GX from the
official Windows x86_64 nightly.

All runs used the same Genesis Plus GX core and EU BIOS at 49.701 fps. With the
archived `verified-combat/standing-save/scd_E.brm`, the earlier ISO passed
`tools/test_stage1a_pal_combat.py` again. The current ISO has the same actor
symbol `$FFC000` but uses a different layout with Q4 X and HP at offset `+9`.
The current build activates Type 2 at frame 2598 with X392 and HP 2. Player HP
falls from 24 to 22 at frame 2748. The earlier ISO activates at 2596 and deals
contact damage at 2744. The initial regression script still assumed the
earlier layout and frame numbers; that decoder and route were corrected below.

The initial runs used a different BRAM with a different inventory and save
history. The input script reverses direction at frame 2597. Extending the
right hold from 117 to 149 frames with that BRAM activates Type 2 at 2599 in
the current ISO. Both ISOs report `R1=$7C` and `R12=$81` at frame 2748 with
overscan disabled. This confirms that the black band in rows 224–239 is within
the 240 active lines. Local reports live in `pal-probe-*` and `scroll-probe-*`
under `build/stg1a-pal-runtime-20261204/`.

The save states in the user-specified
`H:\mednafen-1.32.1-win64\mcs` classify by resident CDRAM header as STG2A
(`.mc0/.mc1`), STG2C (`.mc2`), STG4A (`.mc3/.mc9`) and STG3A (`.mc4/.mc5`);
none is STG1A. `mcs+` is absent. The Mednafen 1.32.1 MD documentation says its
Sega CD emulation is nonfunctional, so the PAL target run used Genesis Plus GX.
[Mednafen MD documentation](https://mednafen.github.io/documentation/md.html).

This preliminary probe's pending items were resolved by the current-source
runtime validation below. It remains useful as the record of why the original
frame assertion was stale.

### Current-source PAL runtime validation — 4 Dec 2026

The official EU/PAL build from the current checkout is
[`valis3-stg1a-checkpoint-20261204.iso`](../build/valis3-stg1a-checkpoint-20261204.iso)
(3,287,040 bytes, SHA-256
`383DFDFB95F66312177BADE0145BADB222786EA49C0D03CCC9503F9B6BF7710E`). It was
run with the same Genesis Plus GX core and EU BIOS at 49.701 fps. The core
captured 320×240 images. The MegaDev SDK definitions confirm `R1=$7C` selects
PAL's 240-line mode and `R12=$81` selects 40-cell/320-pixel width. The black
rows 224–239 in the area-4 capture are drawn inside the active image; they are
not a 224-line capture limit.

The four static room maps and extracted HUD BAT regions compare exactly in the
software map audit: zero color mismatches for 81,920 playfield pixels and
10,240 HUD pixels per room. This checks extracted pixel and palette data; it
does not establish on-screen HUD timing. The combined background/player/blank
atlas uses 837 of 2,048 VDP tile patterns. STG1A backgrounds use CRAM lines
0–2 and Valis uses line 3, keeping the conversion within the four 16-color
lines. The PAL target remains 320×240 with no more than 64 CRAM colors on
screen.

`tools/test_stage1a_pal_combat.py` now decodes the current Type 2 Q4 position,
trace index and HP field, and follows a route that crosses the PCE X=239 spawn
threshold for both BRAM fixtures. On the current ISO, standing contact changes
player HP 24→22; the source damage timer starts at 90 updates. The dash defeats
the normal 2-HP Type 2 without player damage. Raising its HP to 20 measures a
3-point dash hit. The normal fixture defeats it at PAL frame 2749; the upgraded
fixture defeats it at frame 2750. [Normal-fixture report](../build/stg1a-checkout-pal-20261204/combat-current-root-normal/combat.json) ·
[upgraded-fixture report](../build/stg1a-checkout-pal-20261204/combat-current-root-upgraded/combat.json).

All six `tools/test_stage1a_pal_pce_ii.py` cases also pass on this ISO: charged
and quick waves deal 3 and 2 damage; facing away or using the neutral control
leaves Type 2 unharmed; RUN+DOWN defeats it without launching a wave; and
UP+C spends 4 MP on fire without launching the normal weapon. The PCE source
maps fast/charged waves to 7/23 updates, 2 pixels per source update and a
43-update charge threshold. [Current charged report](../build/stg1a-checkout-pal-20261204/pceii-current-charged/action.json) ·
[quick report](../build/stg1a-checkout-pal-20261204/pceii-current-quick/action.json).

The source palette values are now tied to the retail asset, not guessed from
the static VCE. In `STG1A_pal.bin`, the nontransparent entries for Type 2
palette 0 match CDRAM `$A464`, and palette 8 matches `$A564` exactly; only the
transparent color 0 in palette 0 differs. The 64-color Mega Drive adaptation
still matches 25.32% of opaque Type 2 pixels exactly because it must share the
existing room and actor CRAM colors. The current runtime screenshot shows the
extracted Type 2 frame 79 during contact and dash; the [runtime crop](../build/stg1a-checkout-pal-20261204/type2-visual/type2-runtime-crops.png)
places those captures beside the PCE and packed frame-79 assets. The PCE save's
live VCE palette is zero, so a synchronized original-game color capture remains
unavailable. [Palette-source comparison](../build/stg1a-checkout-pal-20261204/type2-visual/palette-source-verification.json).

`tools/test_stage1a_pal_handoff.py` passes on this same ISO from both a fresh
and upgraded campaign. The full route collects the area-1 items, plays the
1,027-update area-3 source script, reaches area 4, enters STG2A, and survives a
cold Continue. A second run restores upgraded inventory, and an additional
save/reboot restores a non-spawn STG2A position. [Handoff report](../build/stg1a-checkout-pal-20261204/handoff-current-20261204/handoff.json).

The user-provided Mednafen folder still contains later-stage saves, not an
STG1A gameplay state. The PCE data here comes from the static STG1A save plus
repeatable synthetic input through the original routines. The observed actor
roster is known for all four areas, and the current PAL combat/handoff passes.
HUD timing is partially mapped: source captures of rooms 0, 1 and 3 show no
HUD in their first 30 neutral updates; room 2's script shows HP/MP and clock
at update 384, then returns to no HUD at update 1027. The software comparison
matches all 1,027 source frames exactly. The PAL capture at frame 3930 is at
script completion and room 3 entry, with no HUD. PAL frame 3333 captures the
HUD-on update 384. STG1A is not closed: live VCE transfer, off-route
spawns and the area-3 player-control gate still need evidence. Keep the
source-faithful auto-script until a PCE trace shows a control interval.
Continue these STG1A checks before STG2A, then follow the PCE sector order.

## STG1A Type 2 and camera frame comparison — 4 Dec 2026

The current official EU/PAL ISO,
[`valis3-stg1a-checkpoint-20261204.iso`](../build/valis3-stg1a-checkpoint-20261204.iso),
was rerun with both normal and upgraded BRAM fixtures. Standing contact takes
Valis from 24 to 22 HP; the dash defeats the natural 2-HP Type 2, and a
20-HP diagnostic target loses 3 HP to the dash. Reports:
[normal BRAM](../build/stg1a-checkout-pal-20261204/combat-exact-iso-rerun-normal/combat.json) ·
[upgraded BRAM](../build/stg1a-checkout-pal-20261204/combat-exact-iso-rerun-upgraded/combat.json).

`tools/compare_stage1a_type2_pal.py` compares the PCE synthetic route with
the same right/left PAL input path and samples every active target frame. The
current ISO hash is
`383DFDFB95F66312177BADE0145BADB222786EA49C0D03CCC9503F9B6BF7710E`; the
Genesis Plus GX core hash is
`3A4E4D1E342015911BDF4B3B6F724F45C687C004047320BAA6DBCD0CA01A1724`.
The 482 PAL samples cover host frames 2597–3078 and PCE source updates
141–716. Type 2 world X/Y and animation pose match in all 482 samples. Its
sprite is visible in 481. The target screen-left position is read from the
serialized sprite table, and camera X is inferred from that position and the
known actor origin; this separates the camera used for sprites from the VDP
background scroll.

The PCE camera ranges from X=61 to 105; the target sprite camera ranges from
X=38 to 97. They match in 0 of 481 visible frames, with a maximum 62-pixel
gap. At PAL frame 2598/PCE update 142, camera is 95 versus 96 and Type 2 is
1 pixel to the right. At frame 2629/update 180, camera is 52 versus 68 and
the actor is 16 pixels right. At frame 3007/update 631, camera is 43 versus
105 and the actor is 62 pixels right. Valis remains at target screen X=143;
the PCE trace moves between X=112 and 143 during this route. The maximum
player screen-position difference is 31 pixels.

The VDP registers still select PAL H40 (`R1=$7C`, `R12=$81`) and H-scroll
base `$BC00` (`R13=$2F`), but the serialized table word at `$BC00` is `0000`
for every sampled frame. The background pixels are identical between the
target captures at frames 2597 and 3007 while the source camera changes. The
current ISO therefore does not apply the observed camera motion to the VDP
background. The remaining camera work is to match the PCE dead-zone/reversal
behavior and make the hardware scroll table follow that camera, then rerun
the frame comparison. STG1A remains open.

The [frame comparison report](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-iso383df-final-20261204/report.json),
[per-frame CSV](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-iso383df-final-20261204/comparison.csv)
and all 482 PNG captures are under `build/stg1a-checkout-pal-20261204/frame-by-frame-pal-iso383df-final-20261204/frames/`.

### PAL camera correction candidate — 4 Dec 2026

The follow-up changes in `game/src/stage1a_state.c` use a stateful PCE camera
dead zone at screen X=112–143, immediately reverse horizontal speed on the
first opposite input update, and write Plane A's HScroll word directly to the
VDP. The previous BIOS DMA call left `$BC00` at zero in the runtime capture.
The official ISO above remains unchanged; this separate PAL candidate is
[`valis3-stg1a-camera-deadzone-reversal-pal-20261204.iso`](../build/valis3-stg1a-camera-deadzone-reversal-pal-20261204.iso),
SHA-256
`6036B8A3B041B7E25491A9A9A5726A29F502473C14768AD6E590D807A823CDAD`.

The same 482-frame route still matches Type 2 world X/Y and pose in every
sample. VDP scroll now changes with the camera, and the background differs
between PAL frames 2597 and 3007. Through the left turn, the camera is within
1 pixel of PCE at update 180 and exact at update 181. Across all 481 visible
Type 2 frames, 12 camera samples match exactly and the maximum gap is 45
pixels; the VDP scroll word equals the PCE camera in 37 samples. The remaining
gap follows the Type 2 hit: PCE moves Valis right from X≈176 to X=242–248,
while the target has no corresponding post-hit movement, so its camera stays
around X=58–60 as the PCE camera reaches 99–105. At PCE update 631, the Type 2
is 45 pixels to the right in the target; Valis is at screen X=112 instead of
143. This leaves the post-hit response and later camera path open.

The [candidate frame report](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-camera-deadzone-reversal-r2-20261204/report.json)
and [per-frame CSV](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-camera-deadzone-reversal-r2-20261204/comparison.csv)
include the captured SAT positions and HScroll values. On this candidate,
normal and upgraded BRAM combat checks still pass: contact takes 2 HP, dash
defeats the normal Type 2 and a 20-HP diagnostic Type 2 loses 3 HP. Reports:
[normal](../build/stg1a-checkout-pal-20261204/camera-reversal-combat-normal-20261204/combat.json) ·
[upgraded](../build/stg1a-checkout-pal-20261204/camera-reversal-combat-upgraded-20261204/combat.json).

### Dash and knockback-loop recheck — 4 Dec 2026

The validated camera candidate remains ISO
[`valis3-stg1a-camera-deadzone-reversal-pal-20261204.iso`](../build/valis3-stg1a-camera-deadzone-reversal-pal-20261204.iso)
(SHA-256 `6036B8A3B041B7E25491A9A9A5726A29F502473C14768AD6E590D807A823CDAD`).
Its normal and upgraded BRAM dash checks pass; the exact-ISO reports are in
[`normal`](../build/stg1a-checkout-pal-20261204/combat-exact-iso-rerun-normal/combat.json)
and
[`upgraded`](../build/stg1a-checkout-pal-20261204/combat-exact-iso-rerun-upgraded/combat.json).
The fresh frame run on this ISO covers 482 PAL frames (2597–3078), PCE updates
141–716: Type 2 world X/Y and pose match in 482/482 samples. Camera matches in
12 samples, with a maximum 45 px gap after the hit; Valis screen position differs
by at most 31 px. See the [report](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-current-iso-6036-20261204-r1/report.json)
and [frame CSV](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-current-iso-6036-20261204-r1/comparison.csv).

An isolated 34 px knockback build with the per-update read/call in the room-3
loop freezes at PCE update 142 (ISO SHA-256
`C1510140DCCB82290CDCAD9166D1AAACA0474D30E8557E549D4EFE061E5167EC`); the dash
assertion then fails because the encounter stops advancing before contact. A
guarded call also freezes at the same update while the recoil byte is zero
(ISO SHA-256 `5A3BA4A42ADEC8CAB948394383977B3BB0ACBCD6D9311AE6BBEEE860C085AEF0`).
Removing just that guard/call pair in a separate copy restores all 482 frame
samples (ISO SHA-256
`5DDA372BEF149A6E5491510D578A8EE25BD70165064D3CAE02C2A3EB53BEF624`); its
contact and dash check passes, with the 2 HP Type 2 defeated at frame 2752 and
the 20 HP diagnostic target losing 3 HP. Its [frame report](../build/stg1a-knockback-nocall-derived-pal-20261204/frame-by-frame/report.json)
and [combat report](../build/stg1a-knockback-nocall-derived-pal-20261204/dash-normal/combat.json)
are under `build/`. These are isolated experiments; the tracked source remains
at the non-knockback checkpoint. The remaining task is to isolate the room-3
loop read/call in disassembly before adding the PCE displacement.

## STG1A room-2 actor replay — 4 Dec 2026

The source SAT trace now drives Types 19, 20 and 22 in the scripted area 3.
`game/src/stage1a_room2_actor_replay.h` contains 1,028 packed six-byte rows:
the initial row and one row for each of the 1,027 source updates. The 9-bit
positions and frame IDs are decoded on the 68000, saving 3,084 ROM bytes
against the uncompressed table. The renderer uses the PCE frame origins,
screen positions and animation IDs instead of the earlier constant-velocity
approximation. Type 19 frame 72 is included in the extracted asset set.

The late room-2 art pack contains 1,548 ROM tiles and a 64-color palette. The
weighted exact-RGB match across its actor frames is 74.48%. Its first VDP
assignment put Type 22 at 1109–1360, Type 19 at 1361–1488 and Type 20 at
1489–1520; that contiguous layout was later replaced because the full static
event bank crossed live VDP tables. Type 19 frames 50/51 and Type 20 frame 52
remain preloaded at 226–353, 630–757 and 490–521. The packer checks these
resident banks against all 23 room-2 maps and the HUD BAT. The earlier
pre-palette Type 20 copy at 437–444 is superseded by per-frame streaming into
the dedicated buffers documented below.

The latest EU/PAL build is
[`stg1a-room2-early-type20-final-pal.iso`](../build/stg1a-room2-early-type20-final-pal.iso)
(3,364,864 bytes; SHA-256
`8559DE6DFEADE6261DFEE99CC4AA84CF82E994A0340A8A6335EA1426D5470F0C`). Genesis
Plus GX ran it at 49.701 fps and captured 320×240. The full synthetic route
reached area 4 and then STG2A at frame 4150.

| PCE update | PCE frame | PAL host frame | Comparison |
|---:|---|---:|---|
| 384 | [PCE](../build/stg1a-checkout-pal-20261204/pce-room3-vce/frame_0384.png) | [3333](../build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/frame_3333.png) | HUD is present; early Type 20 uses bank 437–444 without changing the room map. Stored PCE palette 5 maps exactly to room palette line 3; compare emulator RGB output after color-curve normalization. |
| 512 | [PCE](../build/stg1a-checkout-pal-20261204/pce-room3-vce/frame_0512.png) | [3440](../build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/frame_3440.png) | Type 19/20 geometry is visible; no Plane A pattern corruption. The software comparator does not render this event replay. |
| 608 | [PCE](../build/stg1a-room2-replay-20261204/pce-edge-updates/frame_0608.png) | [3519](../build/stg1a-room2-doublebuffer-route/frame_3519.png) | Current double-buffer capture; the remaining 638-pixel transition residual is not yet attributed. |
| 609–611 | [PCE 609](../build/stg1a-room2-replay-20261204/pce-edge-updates/frame_0609.png), [610](../build/stg1a-room2-replay-20261204/pce-edge-updates/frame_0610.png), [611](../build/stg1a-room2-replay-20261204/pce-edge-updates/frame_0611.png) | [3520](../build/stg1a-room2-doublebuffer-route/frame_3520.png), [3521](../build/stg1a-room2-doublebuffer-route/frame_3521.png), [3522](../build/stg1a-room2-doublebuffer-route/frame_3522.png) | Current route; output-frame cadence is calibrated 6:5, so image pairs do not always share the same script tick. |
| 696 | [PCE](../build/stg1a-room2-replay-20261204/pce-edge-updates/frame_0696.png) | [3596](../build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/frame_3596.png) | Later Type 19 frame is visible. |
| 796 | [PCE](../build/stg1a-room2-replay-20261204/pce-late-updates/frame_0796.png) | [3680](../build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/frame_3680.png) | Scripted actor remains visible at the recorded source position. |
| 1020 | [PCE](../build/stg1a-room2-replay-20261204/pce-late-updates/frame_1020.png) | [3867](../build/stg1a-room2-replay-20261204/pal-early-type20-full-route-capture/frame_3867.png) | Near the end of the script; area 4 follows at frame 3930. |

These captures use the static STG1A save and synthetic input, not a native
gameplay save. Live VCE capture, actor-aware pixel comparison, alternate
spawns, the transition frame and the area-3 control gate remain open. Keep the
source-faithful auto-script until a PCE gameplay capture shows a control
interval; continue the remaining stages in PCE disc order after these STG1A
items are resolved.

## STG1A room-2 palette and VDP transition audit — 4 Dec 2026

The experiment that wrote PCE palette 3 into
`stage1a_room2_script_intro_pal.bin` was reverted. That resource is generated
from 13 captured colors for the ten intro sprite patches, which are active at
updates 1–8. Type 19 and Type 20 use PCE source palette 5. The room-2 base
palette line 3 matches converted palette 5, and
`build/stg1a-room2-replay-20261204/event-objects/report.json` reports 100%
exact source-color mapping for both actors (6,535 Type 19 pixels and 490 Type
20 pixels). The intro palette does not control the actors at updates 384/512.

The zero-mismatch software report covers the maps, HUD and intro patches; it
does not render the later Type 19/20/22 replay. At update 384 the source image
used by that report omits the event actors, while the separate
`pce-room3-vce/frame_0384.png` image includes them. The latter trace has no
per-frame VCE words, so its folder name is not evidence of a live CRAM capture.
Raw PCE and Genesis Plus GX RGB pixels also use different output curves; an
actor comparison must normalize those outputs or compare indexed colors.

Before the page-flip implementation recorded below, the update-608 transition
replaced all 1,280 Plane A cells and changed the palette in place. The PAL
route showed one mixed frame at host frame 3519 and a stable map/palette at
3520. Removing the display toggle, per-row DMA, padded-map DMA, and an
IRQ-locked BIOS map load did not fix it; the padded asset also exceeded the
`MODULE_ROM` region. Those experiments were discarded at that point. The
follow-up section below supersedes this pre-fix status. The local
`dist/valis3_mcd.json` edit is user-owned and stays outside checkpoint commits.

At that point, the next task was to inspect the BIOS map/DMA path and VDP
destination changes, then implement a VBlank-safe map/palette swap. That
investigation and the first page-flip implementation are recorded below.

## STG1A room-2 VDP page flip and frame comparison — 4 Dec 2026

The BIOS map and DMA routines were inspected. The room-2 transition now stages
the next compact 40×32 BAT into the inactive Plane name-table block using 640
32-bit VDP writes. Plane B is temporarily pointed at the currently visible map
and given the same vertical scroll as Plane A, keeping the staged table hidden.
The late palette is queued one PCE update before the switch; at the next loop's
VBlank boundary, both plane-base registers are redirected to the staged table.
The two hardware tables are the existing `$C000`/`$E000` VRAM regions, so this
does not add map data to `MODULE_ROM` or increase the four-line, 64-color CRAM
budget. The switch now happens before the visible line scan.

The EU/PAL build
[`stg1a-room2-doublebuffer-pal.iso`](../build/stg1a-room2-doublebuffer-pal.iso)
has SHA-256
`678A1ECE35E9445ED282234158544F6ACF924BD01A32232837AE48D014140D3F`. The
4,200-frame Genesis Plus GX route ran at 49.701 fps, entered area 4, and
reached STG2A by frame 4150. Host frame 3518 records script tick 607/map 5;
frame 3519 records tick 608/map 6; frame 3520 records tick 610/map 6. The
frame-3519 capture aligns with PCE source update 608. Comparing the 256×224
PCE overlap after masking the top HUD and source SAT rectangles, and fitting
the PCE-to-GPGX color curve per source color, gives 39,298 matching of 39,936
eligible pixels (98.402%). This comparison is reproducible with
[`compare_stg1a_runtime_capture.py`](../tools/compare_stg1a_runtime_capture.py);
it maps each PCE RGB color to the most common same-coordinate Mega Drive RGB,
masks the top 45 rows and source SAT rectangles, and does not read indexed
CRAM or runtime VDP memory.

An independent render of packaged map 6, tiles, and palette matches the PCE
background pixel-for-pixel at source updates 608–611: all 39,936 eligible
pixels match after the same HUD/SAT mask. This checks the extracted map and
tile conversion; the [frame comparison](../build/stg1a-room2-replay-20261204/pce-vs-software-map-update608.png)
shows the source, software render, and empty difference mask.

Two deterministic replays of the current page-flip ISO now serialize the target
VDP at PAL frames 3518–3522. Using the fresh target PNGs and the same source-SAT
mask/normalization, PCE updates 608–611 score 98.4024%, 99.1161%, 99.1286%, and
99.1236%. The old saved PAL 3520 PNG differs from both fresh captures at 2,200
RGB pixels, with two window groups absent; use the fresh recapture for current
measurements. Exact masks from the linked target SAT raise the four scores to
99.0277%, 99.0800%, 99.0930%, and 99.0878%. The capture tables and panels are
under `build/stg1a-vram-layout-20261204/area2-pal-transition-r1/`; the source
PCE frames remain in `build/stg1a-room2-replay-20261204/pce-edge-updates/`.

The PCE source background was separately checked at the full 320×240 H40
width using VRAM snapshots at all 23 room-2 map updates. Source BAT columns
32–39 use only PCE tile `$720`, whose pixel data is empty. The extra 64 pixels
are therefore black in the source and in the port; no additional scenery
should be invented. Snapshots are in
`build/stg1a-room2-replay-20261204/pce-script-vram-snapshots/`. Captures are
in `build/stg1a-room2-doublebuffer-route/`; matching PCE edge frames and SAT
trace are in `build/stg1a-room2-replay-20261204/`.

`tools/render_pce_state.py` now supports `--palette-source valis-cdram` and
`--scroll-x`/`--scroll-y` overrides. The supplied static STG1A save renders
useful room art and HUD when its Valis palette is read from CDRAM, but its SAT
is empty. Saves under `H:\mednafen-1.32.1-win64\mcs` are later phases, not a
live STG1A gameplay state.

Next: attribute the remaining runtime pixel differences using actor and live
palette state, then close the STG1A control-gate and alternate-spawn checks.
Keep the source-faithful script until gameplay evidence shows a control
interval. Finish STG1A before proceeding to later PCE disc phases.

## STG1A Type 2 knockback comparison — 4 Dec 2026

The PCE source sets a 90-update hurt timer and horizontal Q4 impulse `±16` on
normal Type 2 contact. It holds that speed for 31 updates, then decays it. The
recorded player trajectory covers 34 px after the first hit at source update
317.

Before the timer-based candidate documented below, every tested Mega CD
implementation that wrote knockback state stopped the PAL Type 2 replay at
source update 142, before the hit; the captured knockback
bytes are zero after those frames. The comparison with the routine call
disabled advances through updates 141–204 and keeps Type 2 world X/Y and pose
exact for all 53 sampled frames. Its camera is within 4 px and player screen X
within 3 px. Report:
[`PAL isolation comparison`](../build/stg1a-checkout-pal-20261204/frame-by-frame-pal-knockback-isolated-20261204/report.json).

At that checkpoint the next step was to capture the stalled frame's 68000
PC/stack. The investigation below supersedes that step and records the
timer-based implementation and its remaining fidelity limits. Keep
`dist/valis3_mcd.json` out of checkpoint commits.

## STG1A Type 2 knockback candidate integrated — 4 Dec 2026

The disassembly and frame captures narrowed the regression to the earlier
state-writing implementation, so the player response was rebuilt around the
existing 90-update hurt timer. The source PCE route records normal contact at
updates 317, 407, and 625. Its first impulse moves Valis 34 px: 31 one-pixel
steps, followed by decay steps at hurt ages 33, 35, and 39. The Mega CD
candidate stores the facing-derived impulse direction separately from that
timer, clamps the player to the room bounds, and reproduces the same 34 px
profile. The first comparison now retains the scroll behavior instead of the
prior 45 px camera divergence.

The Type 2 `contact_active` trace bit cannot gate body collision: the PCE
damage events at updates 407 and 625 occur while that bit is clear. The target
now checks active state, HP, enemy hit stun, and player invulnerability while
allowing body contact independently of this animation/contact hint. This
reproduces the natural replay's three hurt-timer starts. The PAL transitions
appear at comparison updates 318, 408, and 622 versus PCE updates 317, 407,
and 625. The mapped player world position stays within 5 px of PCE; the third
contact is the largest timing residual and remains a review item rather than
being presented as frame-exact.

The full 3,200-frame PAL capture samples 482 frames across source updates
141–716. Type 2 world X/Y and pose match in 482/482 samples. VDP HScroll,
read directly from the serialized VDP table, stays within 3 px of the PCE
camera; Valis screen X stays within 3 px and world X within 5 px. The comparator
now reports direct HScroll as camera error and keeps the Type 2 SAT-derived
camera estimate as a separate diagnostic because sprite origin/visibility can
skew that estimate.
The report and raw CSV are under
`build/stg1a-checkout-pal-20261204/frame-by-frame-pal-knockback-source-20261204/`.

The combat fixture passes on the same PAL candidate: standing contact lowers
HP 24→22, and dash defeats the 2-HP Type 2 and deals 3 damage at host frame
2751. The packaged ISO used for these results is
`build/stg1a-knockback-timerhit-pal.iso` (SHA-256
`a839d9c2c83648d17c90b140ff7ca1f1bf5d1c8f586aeb8f4e4622295fe325f2`).

This closes the knockback implementation regression, not STG1A. Still open:
capture the live PCE VCE palette, resolve the room-3 control/spawn interval
against PCE evidence, and complete the four-area transition and encounter
review before starting STG2A. Keep `dist/valis3_mcd.json` outside commits and
leave generated captures in `build/`.

## STG1A area-3 input and palette recheck — 4 Dec 2026

The Mednafen folder supplied by the user contains STG2A, STG2C, STG3A and
STG4A saves, but no STG1A gameplay state. The workspace's `.stg1a.mc1` is a
static state. From it, `tools/probe_stg1a_outer_loop.py` ran the original
`$42A3` initializer and `$42D8` frame wrapper for 1,100 updates under three
inputs: neutral, RIGHT held (`$23=$20`), and PCE II pressed once (`$22=$02`).
`$21` bit 2 stayed set in every update. After the initial state, the player
coordinates remain zero; the room index changes at update 1027. No CD sectors
were read because the probe does not run the outer disc/module dispatcher.

The three runs have identical source-rendered frames at updates 1, 384, 608
and 1027. Their captured VRAM and CRAM are byte-identical at those points, as
are player/camera coordinates, event actor frames and script counters. The
CRAM is unchanged from the static save across the route, so these captures do
not establish a live gameplay palette transfer. The selected captures and
traces are under `build/stg1a-review-20261204/area3-neutral/`,
`area3-right/`, `area3-pceii/` and `area3-entry/`.

The PCE frame-608 capture versus PAL host frame 3519 reproduces 39,298/39,936
matching eligible pixels (98.4024%) after the HUD and source SAT masks. The
same runtime comparison at source update 384 versus host frame 3333 is only
55.6131%; source update 384 precedes the area-3 actors' runtime match at 609,
so actor coverage and the background still need separate attribution. The
source wrapper's update-1027 screenshot is a pre-dispatch boundary: it changes
the room index but leaves the prior map resident. It must not be compared as
the initialized next area against PAL host frame 3930.

The observed area-3 script is now confirmed input-invariant for neutral, RIGHT
and PCE II. Alternate starts/off-route behavior still needs a gameplay save;
the live VCE transfer and the pre-update-609 runtime actor comparison remain
open. Continue STG1A before following the PCE disc order to STG2A.

### ACT0 callback trace with vector-write instrumentation — 4 Dec 2026

`tools/run_full_disc.py` now records writes to the System Card VBlank vector
along with the active MPR mapping. In the timed New Game run under
`build/stg1a-callback-audit-matched-20261204/`, the game code at `$F04B/$F050`
writes the vector successively to `$433D`, `$6120`, `$4E67`, then `$4D3A`.
The final `$4D3A` write occurs at instructions 17,254,759–17,254,762 while
MPR2 is `$80`; bank `$80` at `$4D3A` begins `AD 45 3F C9 06 90 06 A9`, a
valid routine. The run reaches the track-6 audio read at LBA 24,427 and
track-2 reads around LBA 4,770, then ends at `$E3C1` with MPR2 still `$80`.
It does not read the ACT0 range at LBA 52,450 or any STG block.

The earlier ACT0 route is now reproducible with its original Run-only pulse
schedule: base 5,000,000 instructions, then 240,000-instruction pulses at
post-run steps 9,000,000, 11,000,000, 13,000,000, and 15,000,000. The capture
is in `build/stg1a-callback-audit-reproduction-20261204/`. It reads ACT0 from
track 20 at LBA 52,450–52,473 (step 18,713,470), 52,478–52,493 (18,713,871),
and 52,494–52,513 (19,062,378).

The vector writer installs `$4D3A` at instructions 16,306,801–16,306,804
while MPR2 is `$80`. At `$7D41`, instruction 18,711,722, the program restores
MPR2 from `$80` to `$82`; the vector remains `$4D3A`. The crash capture has
`20 00 00` at bank `$82` address `$4D41` (`JSR $0000`), while bank `$80` has
executable code there. During BIOS VBlank, callback `$E86A` jumps through
`$4D3A`; the resulting bad control flow reaches `$20D8` and stops on `$0B`.
This reproduces the bank-mismatch failure, but the trace still has
no read from the STG1A block at LBAs 3,744–3,783. Keep the production BIOS shim
and opcode table unchanged while isolating the callback in a temporary probe.

Next, use a reversible diagnostic callback in a build-only runner to determine
whether bypassing the bad mapped callback lets the ACT0 loader reach a stage
block. Then capture live PCE frame/VRAM/CRAM and compare the same source update
with the PAL 320×240 Mega CD build. Keep STG2A behind the STG1A completion gate.

### Post-ACT0 callback and input probes — 4 Dec 2026

The build-only RTI redirect at
`build/stg1a-callback-audit-reproduction-20261204/callback-probe/` avoids the
`$20D8` illegal-opcode stop and reaches 1,322 VBlank IRQs by 45.24M
instructions, but reads no STG1A sectors and returns to the `$E3C1` loop.
Executing the original callback with MPR2 temporarily set to `$80`, then
restoring `$82` on RTI, runs 780 callbacks without a crash but also reads no
STG1A sectors (`callback-bank-probe/`).

An event-driven follow-up (`act0-event-probe/`) detects the first ACT0 sector
at LBA 52,450, then presses Select+Run, I, and II for 240,000 instructions at
offsets 1.5M, 3.5M, and 5.5M. It still ends in `$E3C1` without reads from
LBAs 3,744–3,783. Avoiding the callback fault alone is therefore insufficient;
the next investigation should follow the post-ACT0 CD-DA command and the
system-card loop until the transition that requests STG1A. No live STG1A
gameplay palette or frame has been captured yet.

## STG1A boot-path recheck and capture limit — 4 Dec 2026

I rechecked the supplied Mednafen paths directly. `H:/mednafen-1.32.1-win64/mcs`
contains seven states: STG2A (`.mc0/.mc1`), STG2C (`.mc2`), STG3A
(`.mc4/.mc5`), and STG4A (`.mc3/.mc9`). The sibling `mcs+` path is absent.
The workspace's `.stg1a.mc1` remains the only STG1A state and is static.

The full-disc probe `build/run_until_stage_vce_recheck_20261204.py` reached
about 65 million HuC6280 instructions, 1,911 VBlank IRQs, and 139,865 VRAM
writes. It read audio-track sectors around LBAs 24,439 and 27,367, but did not
read the STG1A block at LBAs 3,744–3,783 or any watched stage block. Its input
was a 30,000-instruction `$04` pulse (I+II+RUN), then neutral input; this is
not the calibrated Run-only `$07` pulse held for 240,000 instructions in
`tools/run_full_disc.py`. Therefore this run only says that its own input path
did not reach a stage load.

The final VRAM/CRAM dumps are
`build/stg1a-live-vce-recheck-20261204_vram.bin` and
`build/stg1a-live-vce-recheck-20261204_cram.bin`. The 1,024-byte CRAM dump has
SHA-256 `573B1F84A8EAD5557BE8D7A32B202DA4B01F8AED2FDBEADEA3E5B1A0891001F6`;
because no STG block was read, it is not evidence of live STG1A gameplay color
transfer and must not be used as the stage palette.

The older multi-pulse full-disc trace in `docs/port-checkpoint-2026-11-15.md` reaches
the ACT0 module but stops at the BIOS callback/MPR mapping failure before any
STG block. Resume that trace, capture the `$2208/$2209` callback and MPR2 at
the failing VBlank, and continue until the first STG1A sector read. Then save
the PCE frame/VRAM/CRAM and compare the same source update to the current
320×240 PAL Mega CD capture. Keep STG2A behind the STG1A completion gate.

### ACT0 timer and natural return recheck — 4 Dec 2026

Correction to the first countdown probe: its value-only hook mistook the
`DEC $3C00` at `$8527` (write callback PC `$852A`) reaching `$13` for the
outer-loop initializer. The actual `$13` initializer is `STA $3C00` at
`$8629` (callback PC `$862C`), followed by `$1E` at `$8631`. The earlier probe
therefore did not bypass the 19×30-VBlank loop; its `$3C00=$0E` at instruction
45.24M was the original loop still in progress.

The corrected build-only probe matches timer stores by both callback PC and
value. It abbreviates those stores at `$8558`, `$862C/$8631`, `$8729`,
`$8855/$885A`, `$8980/$8985`, and `$8A08/$8A0D`; all are diagnostic timing
changes, not source-game behavior. The route passes the overlay waits, reads
track-2 sectors around LBA 4,752, starts CD-DA track 1, then returns to the
System Card `$E3C1` loop by 55.24M instructions. It never reads STG1A LBAs
3,744–3,783. Three additional RUN pulses after the shortened card cause more
track-2 reads and a CD-DA track-3 command, but still no STG1A read; do not use
that accelerated route as a gameplay trace.

I also extended the callback-bank diagnostic with the original timer values.
At 75.24M instructions it had left the 19×30 wait and entered code at `$9623`
after changing MPR5 to `$84`; no STG1A sectors had been requested. By 80.24M
it was back in the System Card `$E3C1` wait with 2,357 VBlank IRQs and no new
CD command. A single calibrated RUN pulse at post-run step 78M leaves it in
`$E3C4` by 85.24M, again with no STG1A reads. These natural-timer traces keep
the callback's temporary bank `$80` mapping only during VBlank and restore
`$82` on return; they do not change the production BIOS shim.

Artifacts and complete logs are in `build/stg1a-callback-audit-reproduction-20261204/`:
`skip-waits-fixed-probe-2/`, `skip-waits-fixed-extended/`,
`post-act0-input-probe/`, `natural-timer-extended/`,
`natural-timer-followup/`, and `natural-post-card-run-probe/`. No live STG1A
gameplay frame or VCE palette has been captured. The next gate is to identify
the input/state transition from the natural System Card return into the stage
loader; until then, continue the four-area source-frame comparisons and keep
STG2A behind STG1A review.

### Area 3 archived frame comparison — 4 Dec 2026

The 55.6131% result at source update 384 applies to the archived
`hud-pal-room2-corrected-capture` build. A recheck uses the same 256×224
source crop, masks rows 0–44 and the source SAT rectangles, and maps each
source RGB to its most frequent same-position target RGB. The target PNGs
are 320×240. Build names below identify the capture folders under
`build/stg1a-checkout-pal-20261204/` (HUD capture),
`build/stg1a-room2-doublebuffer-route/` (doublebuffer capture), and
`build/stg1a-room2-replay-20261204/` (other captures).

| PAL capture | Update 384, host 3333 | Update 608, host 3519 |
|---|---:|---:|
| `hud-pal-room2-corrected-capture` | 24,274 / 43,648 (55.61%) | — |
| `pal-early-type20-full-route-capture` | 43,648 / 43,648 (100%) | 38,335 / 39,936 (95.99%) |
| `pal-all-late-preloaded-capture` | 43,648 / 43,648 (100%) | 38,329 / 39,936 (95.98%) |
| `pal-romdma-route-capture` | 30,266 / 43,648 (69.34%) | 31,380 / 39,936 (78.58%) |
| `stg1a-room2-doublebuffer-route` | — | 39,298 / 39,936 (98.40%) |

Fitting the RGB mapping on either of the two 100% captures and applying it
to the other still matches all 43,648 pixels at update 384. The same
cross-check at update 608 gives 34,398 and 34,392 matches, respectively.
This measures the visible image under the source mask. Target sprite pixels
outside that mask can affect the result. The RGB mapping can merge source
colors and is not a measurement of VCE or CRAM contents. The eight PAL PNGs
show 32–44 distinct RGB values each. An audit of the 64 CRAM entries and
their palette lines requires serialized VDP state for the selected build.

### Area 2 VDP layout audit before chunk deduplication — 4 Dec 2026

The archived Genesis Plus GX 1.7.6 states `core_state_2597.bin` through
`core_state_2599.bin` in
`build/stg1a-checkout-pal-20261204/frame-by-frame-pal-knockback-pc-diag-20261204/`
have VDP registers `$01=$7C`, `$0C=$81`, and `$10=$01`. These confirm the
320×240 PAL layout with 64×32 planes. All three states have the same 64 CRAM
words with 47 distinct values and 59 nonzero entries.

Before the correction below, the area-2 loader in `game/src/stage1a_state.c`
uploaded 960 event patterns starting at tile 837 (`$68A0–$E09F`), then filled
the two plane maps. It also writes the horizontal scroll words and updates
the SAT during play. The following overlaps use the table addresses read from
the archived states and the default layout restored by the room loader. These
are static allocation findings. The archived states do not capture the
affected area-2 animation frames.

| Table | Overlap in VRAM | Bytes | Type 16 frame IDs whose descriptor intersects it |
|---|---|---:|---|
| SAT, 80 entries | `$B800–$BA7F` | 640 | 119 |
| HScroll, two plane words | `$BC00–$BC03` | 4 | 119 |
| Plane A, 64×32 | `$C000–$CFFF` | 4,096 | 114, 112, 116, 117 |
| Plane B, 64×32 | `$E000–$E09F` | 160 | 118 |

Use `tools/check_vdp_vram_layout.py` to check simultaneously live tile and
table ranges. The measured allocation can be reproduced with:

```powershell
py -3 tools/check_vdp_vram_layout.py --tiles base:0:837 --tiles event:837:960 --table SAT:0xB800:640 --table HScroll:0xBC00:4 --table PlaneA:0xC000:4096 --table PlaneB:0xE000:4096
```

This command records the pre-deduplication layout. The current room-1 event
blob and descriptors are described next.

### Area 2 VDP allocation corrected — 4 Dec 2026

`tools/pack_stg1a_event_objects_md.py` now shares byte-identical whole chunks
with matching dimensions in the room-1 event bank. The chunk palette remains
in each SAT descriptor, so pattern bytes can be reused across palette lines
without changing any of the four 16-color CRAM lines. The 19 PCE event frames
still use 116 chunks, while the bank drops from 960 tiles (30,720 bytes) to
240 unique tiles (7,680 bytes), saving 720 patterns.

All 116 chunks were checked against the pre-compaction bank: tile bytes,
rectangle geometry, palette line and PCE-to-Mega-Drive pixel metrics match for
all 19 frames. The regenerated frame-comparison atlas is byte-identical to the
previous 19-frame PCE-versus-Mega-Drive software comparison (SHA-256
`A928088A91266CC351568ACC1AEAF1391832B4A35276987D287D7B15C758BE38`). This
does not claim a live Mega CD capture. The source remains 256×224 and the
target scene remains 320×240 PAL.

The live area-2 event allocation is now tile IDs 837–1076 (`$68A0–$869F`),
ending before the SAT at `$B800`, HScroll at `$BC00`, and 64×32 plane maps at
`$C000` and `$E000`. The 837-pattern base plus 240 event patterns use 1,077
pattern IDs, below the 2,048-pattern VRAM limit. The layout check passes:

```powershell
py -3 tools/check_vdp_vram_layout.py --tiles base:0:837 --tiles area2events:837:240 --table SAT:0xB800:640 --table HScroll:0xBC00:4 --table PlaneA:0xC000:4096 --table PlaneB:0xE000:4096
```

At the time of this area-2 audit, physical area 3 (C room 2) still uploaded a
576-pattern event bank at tiles 1109–1684, overlapping SAT, HScroll and Plane
A. That upload has since been removed; the corrected active-frame allocation
and PAL comparison are recorded next. Keep STG1A open until all four areas and
the STG2A handoff are verified.

### Area 2 PAL frame-by-frame capture — 4 Dec 2026

The compact bank from `e7f0003` was checked in a fresh EU/PAL build based on
`22f68c5`. A new compile-time guard in `game/src/stage1a_state.c` rejects an
event bank that overlaps the base patterns or reaches into the H40 sprite
table at `$B800`. A second build with the guard reproduced all 260 captured
PNG files and decoded VDP records byte for byte. The guarded ISO SHA-256 is
`982231F094C3ED78DCC2F53192EF0108DD5B1B0E5337AE94C29B466DD656086E`.

Genesis Plus GX ran at 49.701 fps. In all 200 compared PAL frames, the VDP
reported 320×240 with 64×32 planes. The area-2 bank at `$68A0–$869F` matched
all 7,680 packed bytes and every linked event sprite referenced patterns
within tiles 837–1076. All 64 CRAM entries matched the packed room palette
in all 200 frames. They contain 51 distinct words, 60 nonzero entries and
produce 26–34 visible RGB colors per full target frame.

A private PAL Continue checkpoint starts in room 1 at X=32, Y=208. The PCE
side runs 240 neutral updates of `$42D8` after initializing room 1 from the
static Mednafen state. PAL frames 2386–2585 map to PCE updates 1–240 as
`floor((PAL frame - 2385) * 6 / 5)`. The Type 16 arrival and the Type 17 pose
change anchor the alignment at PAL 2387/PCE 2 and PAL 2458/PCE 87. Forty PCE
updates fall between PAL frames at this cadence.

| Region of the 256×224 common viewport | Matching pixels | RGB match |
|---|---:|---:|
| Background outside HUD and both consoles' sprite rectangles | 7,888,794 / 7,888,794 | 100.00% |
| Union of sprite rectangles outside HUD | 765,046 / 1,276,006 | 59.96% |
| Entire overlap outside HUD | 8,652,904 / 9,164,800 | 94.41% |

The comparison excludes rows 0–44 and normalizes a source RGB to the most
frequent matching target RGB at the same position. The sprite-region score
includes the background between sprite pixels. The PCE trace changes
object 22 from Type 16 to Type 18 at update 216. That event and the remaining
sprite differences stay open. The PCE render uses a replay initialized from
the static save, so the comparison does not establish a live VCE capture.

The comparison CSV, selected side-by-side frames, serialized VDP data and
replay scripts are in `build/stg1a-area2-pal-frames-20261204-r1/`.

### Area 3 active-frame VDP streaming and PAL comparison — 4 Dec 2026

Room 2 no longer DMA-copies the complete 576-tile static event atlas into
VRAM. The 68000 loads the current frame for each source actor into a dedicated
pattern buffer and replaces that buffer when its replay frame changes. Type
22 uses tiles 1109–1360 (bytes $8AA0–$AA1F), Type 19 uses 1664–1791
($D000–$DFFF), and Type 20 uses 1920–1951 ($F000–$F3FF). The intro Type 22
frame occupies its full 252-tile buffer; Type 19 and Type 20 stay within their
128- and 32-tile capacities. Early Type 19/20 frames now stream from the
compacted source atlas instead of borrowing a pattern interval used by other
assets.

The ranges are clear of the PAL H40 SAT at $B800–$BA7F, HScroll at
$BC00–$BC03, Plane A at $C000–$CFFF, and Plane B at $E000–$EFFF. The resident
fast-animation frames remain at 226–353, 630–757 and 490–521; the packer
checks them against every area-3 map and the HUD BAT. It also rejects
streaming buffers that exceed VRAM, overlap one another, or intersect a live
VDP table. The combined layout check passes:

```powershell
py -3 tools/check_vdp_vram_layout.py --tiles base:0:837 --tiles script:837:112 --tiles scriptsprites:949:160 --tiles type22:1109:252 --tiles type19:1664:128 --tiles type20:1920:32 --table SAT:0xB800:640 --table HScroll:0xBC00:4 --table PlaneA:0xC000:4096 --table PlaneB:0xE000:4096
```

The EU/PAL ISO built from this code runs at 49.701 fps and captures 320×240.
The fresh and upgraded campaign routes pass the 1,027-update area-3 replay,
the exit into area 4, the STG2A handoff and cold Continue checks. The first
capture attempt used a CUE whose data-track path pointed to a nonexistent
subfolder; the corrected CUE uses the ISO at the build root. The route report
is in build/stg1a-vram-layout-20261204/pal-handoff-corrected-cue/.

PCE frames were rendered from the static STG1A save through the original
outer-loop routine. The comparison crops the target to 256×224, masks PCE HUD
rows 0–44 and source SAT rectangles, and normalizes each source RGB to the
most common same-position Mega Drive RGB. This measures scene alignment, not
the hardware CRAM values.

| PCE update | PAL host frame | Matching pixels | Match |
|---:|---:|---:|---:|
| 608, palette/map transition | 3519 | 39,298 / 39,936 | 98.4024% |
| 609 | 3520, fresh recapture | 39,583 / 39,936 | 99.1161% |
| 610 | 3521 | 39,588 / 39,936 | 99.1286% |
| 611 | 3522 | 39,586 / 39,936 | 99.1236% |

The earlier mixed-color diagnosis came from the in-place map/palette update and
is superseded by the double-buffer capture. A fresh serialized run shows
Plane A/B at `$E000` with the old palette at frame 3518 (39 distinct words, 45
nonzero entries), then Plane A/B at `$C000` with one unchanged CRAM hash across
frames 3519–3522 (34 distinct words, 43 nonzero entries). The newer exact SAT
and palette attribution is recorded below; it supersedes the older 32/42 count
and the old saved PAL 3520 comparison.
For the following area entry, the room-2 source replay changes its room index
to 3 at update 1027 but still renders the room-2 BAT because that probe does
not run the next room initializer. That frame is not a valid area-4 comparison.
Initializing source room 3 separately and comparing its first update to PAL
frame 3930 gives 37,703 / 44,288 matching pixels (85.13%). The comparison
panels and JSON reports are kept under
build/stg1a-vram-layout-20261204/comparisons/.

This validates the scripted area-3 buffers and entry into area 4. It does not
provide a live VCE/CRAM capture. The area-3 player-control gate, off-route actor
states, attribution of the room-2 transition residual, and full area-4 frame
coverage remain open.

### PAL display and palette audit — 4 Dec 2026

Genesis Plus GX replayed the existing EU/PAL ISO at 49.701 fps. Six sampled
STG1A frames report 320×240, with VDP registers `$01=$7C`, `$0C=$81` and
`$10=$01`. The table counts distinct words across all 64 CRAM entries, including
zero. A CRAM entry can be present even when the frame uses no pixels from it.

| PAL host frames | Scene | Output | Distinct CRAM words | Nonzero entries |
|---|---|---|---:|---:|
| 3333 | STG1A earlier route | 320×240 | 38 | 45 |
| 3518, fresh recapture | STG1A before the palette swap | 320×240 | 39 | 45 |
| 3519–3522, fresh recapture | STG1A at and after the swap | 320×240 | 34 | 43 |
| 3930 | STG1A area 4 | 320×240 | 41 | 52 |
| 4150 | STG2A after the handoff | 256×224 | 55 | 59 |

The new serialized CRAM is byte-identical across frames 3519–3522. At frame 3519
both plane registers already point to `$C000`, the base they use on both later
samples. The visible transition mismatch therefore persists in the capture
despite those states agreeing at the end of the frame. The audit did not
capture timings within a frame. At 4150 the VDP registers read `$01=$64` and
`$0C=$00`, confirming the narrower output after the handoff. The report is in
`build/stg1a-vram-layout-20261204/vdp-register-audit/report.json`.

### Session handoff before area-2 VRAM correction — 4 Dec 2026

That earlier handoff recorded commit `c2f823f`; the later audit is commit
`57a94e9`. The System Card probe sequence did not produce a live STG1A frame.
The latest checkpoint and next tasks are recorded in
`docs/port-checkpoint-2026-12-01.md`. Keep STG2A blocked until all four STG1A
areas, combat and the stage handoff are verified.

### Área 4: scroll PCE e comparação alinhada — 4 de dezembro de 2026

Uma comparação do replay completo do PCE em C `room 3` mostra `VDC scroll X = 0`
do update 1 ao 289, mesmo quando a câmera de sprites chega a X=105. O runtime
PAL agora mantém o HScroll em zero nessa sala e usa a câmera para deslocar
sprites. Essa correção é específica da área 4; o scroll das outras áreas segue
seu próprio comportamento medido.

Alinhei os quadros pela cadência PAL 6:5, com o update PCE 1 no quadro PAL
2390. O comparador recorta o alvo 320×240 para 256×224, ignora as linhas de HUD
0–44 e os retângulos SAT da fonte, e ajusta as cores RGB pela cor Mega Drive
mais frequente no mesmo ponto. Isso mede o alinhamento da cena; não prova uma
transferência CRAM/VCE idêntica.

| Update PCE | Quadro PAL | Pixels iguais | Acordo |
|---:|---:|---:|---:|
| 1 | 2390 | 43.940 / 44.288 | 99,21% |
| 175 | 2535 | 43.741 / 44.032 | 99,34% |
| 253 | 2600 | 43.986 / 44.288 | 99,32% |
| 265 | 2610 | 44.173 / 44.512 | 99,24% |
| 277 | 2620 | 43.766 / 44.128 | 99,18% |
| 289 | 2630 | 43.319 / 43.744 | 99,03% |

Depois renderizei os 289 updates PCE e capturei todos os 241 quadros PAL da
janela 2390–2630. A cadência 6:5 mapeia cada quadro PAL para um update PCE
distinto. No recorte 256×224, ignorando HUD e os retângulos SAT da fonte, o
acordo normalizado por quadro ficou entre 98,81% e 99,34% (mediana 99,21%, média
99,19%). A menor amostra é PCE 125/PAL 2494. A normalização escolhe por quadro
a cor Mega Drive mais frequente na mesma posição para cada cor PCE; portanto,
isso mede alinhamento visual da cena, não igualdade dos valores RGB/VCE/CRAM.
O CSV com todos os pares, relatório e painel estão em
[`comparison.csv`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-r1/pal-comparison/comparison.csv),
[`report.json`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-r1/pal-comparison/report.json)
e [`comparison-panel.png`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-r1/pal-comparison/comparison-panel.png).
O probe reproduz neutro até PCE update 108, RIGHT em 109–252 e depois neutro;
continua sintético sobre o snapshot estático, não cobre toda a fase nem combate.

Também comparei o Type 2 usando o slot PCE 9 e a estrutura `stage1a_type2` na
RAM 68000. Calibrei a entrada do Mega CD em dois quadros PAL antes do evento
aparente do harness para igualar o momento em que o jogo consome o botão no
VBlank. Com RIGHT do PCE nos updates 109–252 e a cadência PAL 6:5, foram
comparados 34 quadros ativos: a pose coincide em 34/34; a coordenada de mundo
do inimigo coincide em 27/34 e difere no máximo 1 px (média absoluta 0,21 px).
Nos 33 pontos com câmera disponível, a coordenada de tela do inimigo fica 1–3
px à direita (média 1,24 px). A posição de tela do jogador coincide em 37/37;
sua coordenada de mundo no alvo fica 1–4 px atrás (média absoluta 1,45 px),
indicando que o restante do erro visual do inimigo acompanha a câmera, não a
simulação/pose do ator. Os pares dos updates PCE 253 e 289 mantêm Y de tela 192,
HP 2 e contato ativo. CSV e resumo estão em
[`actor_alignment.csv`](../build/stg1a-vram-layout-20261204/area4-pce-pal-input-calibrated/actor_alignment.csv)
e [`actor_alignment.json`](../build/stg1a-vram-layout-20261204/area4-pce-pal-input-calibrated/actor_alignment.json).
O replay PCE de slots e inputs está em
[`pce-room3-pal-aligned-actors.json`](../build/stg1a-vram-layout-20261204/pce-room3-pal-aligned-actors.json).

Esses quadros vêm do save estático e de entrada sintética, não de uma gravação
Mednafen de gameplay. A comparação confirma o fundo e o comportamento do Type 2
na rota medida. A auditoria vertical encontrou BYR=56, câmera de atores Y=512
e jogador Y=208; o sprite normal do alvo aparecia 24 px abaixo do PCE. Corrigi
a origem de desenho só para o jogador normal da área 4 e a nova captura reduz
o desvio da primeira linha rosa a zero nos 209 pares válidos. Ainda faltam
cobertura de outros spawns/estados, captura ao vivo das 64 cores CRAM/VCE e
comparação visual da saída. No ISO com HScroll corrigido, o teste de rota nova
e com upgrades passou pela saída da área 4, handoff para STG2A e Continue frio.
O relatório está em
[`handoff.json`](../build/stg1a-area4-background-static-pal-20261204/handoff-corrected-r2/handoff.json).
Isso valida a transição funcional, não uma comparação visual quadro a quadro
da saída. O gate de deslocamento fica caracterizado apenas para a rota medida
da área 3; continuam abertas outras entradas/ramificações e a atribuição do
resíduo visual na transição da sala 2. A revisão final da STG2A espera o
fechamento do STG1A.

O diretório Mednafen informado pelo usuário, `H:\mednafen-1.32.1-win64\mcs`,
contém slots `.mc0`–`.mc5` e `.mc9`, mas os tags residentes são STG2A, STG2C,
STG3A e STG4A; nenhum é STG1A. `mcs+` não existe. O único snapshot local de
STG1A continua em `states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1`.
Assim, a cobertura quadro a quadro acima segue limitada ao input sintético.

### Área 4: posição vertical na janela capturada

Nos 289 updates do PC Engine, o scroll Y do VDC permanece em 56, a origem Y
da câmera de atores permanece em 512 e o jogador permanece em Y=208 em relação
à câmera. O Type 2 mantém Y=192 em todas as 41 amostras ativas do PCE e nas
34 amostras ativas da RAM do Mega CD, onde o ator já usa coordenadas da tela.

Nas imagens, usei os pixels rosa próximos ao X do jogador como referência.
Em todos os 209 pares em que a seleção encontrou pixels dos dois lados, a
primeira linha rosa aparece 24 px abaixo no Mega CD. A última linha varia
entre 23 e 25 px abaixo. Os outros 32 pares não forneceram uma amostra dos
dois lados com esse filtro. O resultado mede a posição dos pixels renderizados
nesse trecho; a coordenada de mundo e a posição visual do sprite são medidas
distintas.

### Área 4: alinhamento vertical do jogador — 4 de dezembro de 2026

O sprite normal era desenhado em `Y−32`, embora a coordenada do PCE esteja em
Y de tela após a subtração do scroll VDC 56. Alterei `stage1a_state.c` para
desenhar essa pose em `Y−56` somente na área 4. Não movi o plano de fundo nem
os offsets das sequências PCE II/Type 2, que já vêm dos dados de origem.

Compilei o ISO EU/PAL
[`valis3-stg1a-yalign-20261204.iso`](../build/valis3-stg1a-yalign-20261204.iso)
e repeti os 241 pares PAL 2390–2630 com o mesmo save estático, entrada sintética,
core e BIOS europeu validado. No recorte 256×224, o acordo normalizado por cor
ficou entre 99,0826% e 99,9796% (mediana 99,7403%, média 99,7264%), acima da
média anterior de 99,1919%. Pela mesma máscara rosa (209 pares válidos), a
primeira linha do jogador coincide nos 209; a última difere 0 px em 137, −1 px
em 69 e +1 px em 3. Os 32 pares restantes não passam pelo filtro. Isso mede a
posição da imagem, não valida os valores VCE/CRAM. CSV, painel e resumo estão
em [`comparison.csv`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-yalign-r3/pal-comparison/comparison.csv),
[`comparison-panel.png`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-yalign-r3/pal-comparison/comparison-panel.png)
e [`report.json`](../build/stg1a-vram-layout-20261204/area4-framebyframe-20261204-yalign-r3/pal-comparison/report.json).

Próximo: cobrir outros spawns/estados do Type 2, registrar uma captura de
gameplay das cores VCE/CRAM, atribuir o resíduo visual da transição da sala 2 e
investigar entradas alternativas da área 3.
STG2A só entra em revisão final depois de fechar as quatro áreas de STG1A.

### Área 4: ações PCE II e RUN+DOWN em captura PAL — 4 de dezembro de 2026

Capturei a saída real do ISO EU/PAL com o core Genesis Plus GX a 49,701 fps,
BIOS europeu validado e a correção vertical atual. A referência PCE vem do
snapshot estático STG1A com os eventos sintetizados; não é um save nem uma
gravação de gameplay.

Para PCE II, a borda A do harness ocorre no quadro PAL 2716. A ação aparece nos
quadros 2719–2737 e volta à pose normal em 2738: 19 quadros PAL, compatíveis
com os 23 updates PCE ativos convertidos pela cadência 6:5. O painel compara
os 19 quadros visíveis com os updates PCE amostrados pela fórmula
`1 + floor((PAL−2719) × 6/5)`. A sequência mostra preparação, arco de ataque,
recuperação e retorno na mesma ordem. Como 60 updates PCE são distribuídos por
50 quadros PAL, alguns updates não aparecem em uma imagem de saída distinta;
essa fórmula alinha a cadência e não mede latência dentro do VBlank.

Para RUN+DOWN, capturei todos os quadros PAL 2746–2780. O primeiro quadro da
esquiva é 2750, o último é 2776 e a pose normal reaparece em 2777. São 27
quadros PAL, coerentes com os 32 updates PCE (26,67 quadros a 50 Hz). O painel
pareia cada quadro 2750–2776 com o update `45 + floor((PAL−2750) × 6/5)` e
inclui os limites anteriores e posteriores. A sequência de poses, rastros e
deslocamento acompanha a referência PCE na ordem esperada.

Os painéis de comparação são
[`PCE II, 19 quadros PAL`](../build/stg1a-vram-layout-20261204/action-pceii-yalign-r1/action-pairs-full-19-pal-frames.png),
[`RUN+DOWN, pré-ação e PAL 2750–2762`](../build/stg1a-vram-layout-20261204/action-dash-pal-yalign-r2/action-dash-pairs-1.png)
e [`RUN+DOWN, PAL 2763–2777`](../build/stg1a-vram-layout-20261204/action-dash-pal-yalign-r2/action-dash-pairs-2.png).
Os recortes do painel RUN+DOWN deslocam a janela Mega Drive 72 px para alinhar
a personagem; os testes também começam em posições diferentes. Portanto,
esta é uma comparação visual de pose e cadência, não uma medição de X de mundo,
igualdade pixel a pixel ou valores ao vivo de VCE/CRAM.

### Área 4: saída e primeiros quadros jogáveis de STG2A — 4 de dezembro de 2026

Repeti a rota desde uma cópia limpa do checkpoint europeu, posicionada na área
4, com o evento RIGHT calibrado em PAL 2388 para ser consumido a partir do
quadro PAL 2390. No PCE, o trace sintético alcança X≥242 no update 143 e chama
o carregador de CD em `$E3C4` no update 238, após 95 updates na condição de
saída. O frame 238 já pertence ao carregador e não fornece uma imagem válida
da área para comparação.

Nos 198 pares válidos PCE/PAL (updates PCE 1–237 e PAL 2390–2587), o recorte
comparável ficou entre 98,8765% e 99,9842% de acordo normalizado por cor, com
mediana 99,7093% e média 99,5778%. A máscara exclui HUD e retângulos SAT; a
métrica descreve alinhamento do cenário nessa rota, não a posição dos atores
nem os valores ao vivo da VCE/CRAM. O resumo e os últimos pares válidos estão
em [`exit-valid-summary.json`](../build/stg1a-vram-layout-20261204/area4-exit-compare-calibrated-r1/exit-valid-summary.json)
e [`exit-final-valid-pairs.png`](../build/stg1a-vram-layout-20261204/area4-exit-compare-calibrated-r1/exit-final-valid-pairs.png).

Na captura limpa PAL, o módulo muda de STG1A para STG2A no quadro 2602. Pela
cadência 6:5, esse ponto equivale ao update PCE 255, 17 updates depois do ponto
de transferência PCE 238. A imagem ainda mostra a área 4 no quadro 2602; seguem
o padrão de transição nos quadros 2603–2625, tela preta em 2626–2641 e quadros
intermediários sem personagem/HUD em 2642–2654. A personagem e o HUD aparecem
no PAL 2655, e os inimigos entram na imagem no 2670. RIGHT permanece pressionado
até PAL 2687 e a sequência
mostra a personagem avançando já em STG2A. Os painéis quadro a quadro estão em
[`transição PAL 2600–2650`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r2/pal-transition-2600-2650-contact.png)
e [`STG2A PAL 2635–2699`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r3/pal-transition-2635-2699-contact.png);
o registro do módulo fica em
[`module-transitions-r3.json`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r3/module-transitions-r3.json).

O rastreamento dos pixels rosas do jogador em todos os 198 quadros válidos
mantém a borda esquerda entre 1 e 4 px antes da coordenada PCE `world_x−camera_x`
(média −2,197 px, influenciada pela pose). No PAL 2509, equivalente ao update
PCE 143, o trace PCE chega a X=242; o jogador do alvo ocupa X=139–160 e a
coordenada PCE de tela é 143. Isso não expõe o X de mundo nem o contador local
do alvo, mas não aponta atraso de movimento como origem dos 17 updates. O
resumo está em
[`actor-pixel-track-summary.json`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/actor-pixel-track-summary.json)
e os pares próximos ao contato, em
[`exit-actors-pce-pal-2535-2587.png`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/exit-actors-pce-pal-2535-2587.png).

O código aponta para o custo do checkpoint síncrono. `engine_transition_scene`
chama `engine_save_position` antes de atribuir `next_module`; a gravação envia
seis blocos de inventário de 8 bytes por `CMD_STAGE_INVENTORY`, depois
`CMD_WRITE_POSITION`, cuja rotina grava e relê a BRAM para verificar o registro.
O disparo de saída PCE equivalente ao update 238 cai por volta de PAL 2588; o
módulo muda em PAL 2602 (update equivalente 255). Os 17 updates ficam nesse
trecho de gravação e validação. A atribuição explica a janela observada, mas os
tempos de cada handshake ainda não foram medidos separadamente. O trace PCE
continua sem render válido após o update 238, então não há comparação visual
PCE durante o carregador nem na primeira cena de STG2A.

A captura completa também mede a geometria de saída: STG1A mantém 320×240 até
PAL 2625; em PAL 2626 o core informa 256×240; de PAL 2627 em diante, incluindo
a primeira imagem jogável de STG2A em PAL 2655, informa 256×224. Portanto, a
próxima fase ainda precisa passar ao modo H40 320×240 do alvo Mega Drive. As
faixas e os painéis em geometria nativa estão em
[`video-geometry-ranges.json`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/video-geometry-ranges.json),
[`PAL 2600–2650`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/pal-transition-2600-2650-mixed-geometry.png)
e [`PAL 2635–2699`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/pal-transition-2635-2699-mixed-geometry.png).

### Área 4 e abertura de STG2A: orçamento de cores PAL — 4 de dezembro de 2026

Contei as cores RGB distintas nos PNGs PAL diretos da rota calibrada. Nos 213
quadros da área 4 (PAL 2390–2602, 320×240), cada imagem usa 28–32 valores RGB;
nos 45 quadros com HUD da abertura de STG2A (PAL 2655–2699), 45–52 valores
RGB por imagem. O PAL 2654 ainda mostra apenas o cenário, com 15 cores.
Todos os quadros amostrados ficam abaixo do limite de 64.
O relatório inclui a janela, dimensões e intervalos de quadros máximos em
[`pal-visible-color-counts.json`](../build/stg1a-vram-layout-20261204/area4-exit-followup-calibrated-r4/pal-visible-color-counts.json).

Como verificação do hardware, a auditoria VDP existente registrou 41 palavras
CRAM distintas (52 entradas não zero) no PAL 3930 da área 4 e 55 palavras
distintas (59 não zero) no PAL 4150 de STG2A. Esses estados são amostras
separadas do replay PAL; o relatório pode ser consultado em
[`vdp-register-audit/report.json`](../build/stg1a-vram-layout-20261204/vdp-register-audit/report.json).

Isso confirma que as imagens amostradas do alvo cabem no orçamento de 64 cores,
mas não demonstra equivalência com uma paleta VCE PCE ao vivo nem cobre todos
os atores/estados da STG1A. O único estado PCE STG1A local é estático e tem 37
palavras VCE distintas; as linhas VCE 5 e 6 estão zeradas. A rechecagem do disco
completo não leu setores STG1A, então seu dump de 1.024 bytes não representa a
paleta de gameplay. A comparação VCE→CRAM de gameplay segue aberta.

## STG1A room-2 residual attribution — 4 Dec 2026

Two independent replays of ISO SHA-256
`678A1ECE35E9445ED282234158544F6ACF924BD01A32232837AE48D014140D3F` produced
byte-identical PNG, SAT, VRAM, CRAM, VSRAM, register, and RAM snapshots at PAL
frames 3518–3522. They replace the older saved route frames for this comparison:
the old PAL 3520 PNG differs at 2,200 RGB pixels from both recaptures, with two
window groups missing. The old score for PCE update 609/PAL 3520 is therefore
superseded.

With the same 256×224 crop, HUD/source-SAT mask, and per-source-RGB mapping, the
fresh PNG scores for PCE updates 608–611 are 98.4024%, 99.1161%, 99.1286%, and
99.1236% (39,298, 39,583, 39,588, and 39,586 of 39,936 pixels). Adding the exact
visible linked-SAT rectangles decoded from the same GPGX state gives 99.0277%,
99.0800%, 99.0930%, and 99.0878%. For update 611, the union mask covers 1,568
target actor pixels; 287 of the 350 remaining mismatches lie at x=192–255,
y=160–223, outside both source and target SAT rectangles. The per-pair report
and panels are in
[`exact-sat-comparisons`](../build/stg1a-vram-layout-20261204/area2-pal-transition-r1/exact-sat-comparisons/).

The serialized target uses Plane A/B base `$C000` from PAL 3519 onward, with
the same CRAM hash `267b5b1e8e2141971ab262a91579d79125fee5164d4c0b283ba347943333f509`
through frame 3522 (34 distinct words, 43 nonzero entries). At update 611/PAL
3522, all 1,280 map-6 entries match the packaged table, and all 3,584 bytes of
the active 112-tile bank match after the VDP's 16-bit word order is decoded.
The visible linked target sprites end at x=184. Thus the far-right residual is
not caused by a wrong page, tile bank, screen offset, or actor box.

Pixel-level VDP decoding narrows the color residual: 222 mismatches are PCE
`#240048` versus Mega Drive `#200041` (the target's 3-bit CRAM color at index
39), and 128 are PCE `#DADADA` versus black. Those 128 use target tile color 10,
CRAM index 58 (palette line 3, slot 10), whose live value is zero; the packaged
late palette expects GPGX 9-bit color `0x1B6` there. The active map/tiles match
the assets, so the remaining issue is the late palette allocation or its
runtime update. A dry-run allocator fits all 120 post-flip tile/palette pairs
in three background lines with exactly 16 colors per line, leaving line 3 for
sprites. This candidate has not yet been integrated or replay-verified.
Diagnostics are in
[`room2-vdp-assets-update611.json`](../build/stg1a-vram-layout-20261204/area2-pal-transition-r1/room2-vdp-assets-update611.json),
[`residual-update611-exact-sat.json`](../build/stg1a-vram-layout-20261204/area2-pal-transition-r1/exact-sat-comparisons/residual-update611-exact-sat.json),
and [`try_three_background_palette_lines.py`](../build/stg1a-vram-layout-20261204/area2-pal-transition-r1/try_three_background_palette_lines.py).

Next: reserve the fourth CRAM line for the active sprite palette, rebuild the
late room-2 palette with the three-line assignment, then capture PAL 3519–3522
again and check both background colors and actors. The PCE reference still
comes from the static STG1A save; live VCE capture, other room-2 spawns and
event routes, area-3 controls, and full area-4 coverage remain open. Keep STG2A
behind STG1A completion, then continue in PCE order: STG2A, STG2B, STG2C, STG3A,
STG3B, STG4A, STG4B, STG4C, STG5A. Revalidate each phase at 320×240 and within
64 visible colors.

## STG1A room-2 three-line palette replay — 4 Dec 2026

The background allocator now uses CRAM lines 0–2, 16 colors per line, and
reserves line 3 for actors. It produces 115 post-flip tiles with no color
quantization. The EU/PAL ISO is
[`stg1a-room2-three-bg-lines-pal.iso`](../build/stg1a-room2-three-bg-lines-pal.iso),
SHA-256 `DD024DD5F77314A3FBF59958872909AB06F40215843F73D01909057688B8A5CD`.

The replay at 49.701 fps entered map 6 at `$C000`. Its 1,280 map entries and
3,680 active tile bytes match the packaged assets (the tile data matches after
decoding GPGX's 16-bit VDP word order). With the HUD and both source/target SAT
rectangles excluded, the normalized PCE updates 608–611 match PAL frames
3519–3522 at 100%: 38,368/38,368, 37,744/37,744, 37,744/37,744, and
37,712/37,712 pixels. The comparison panels and VDP audit are in
[`three-bg-lines-r1`](../build/stg1a-vram-layout-20261204/area2-pal-transition-r1/three-bg-lines-r1/).

The actor palette is still not validated. The frame-3522 BIOS palette cache
matches the expected late palette through CRAM index 50; indices 51–63 retain
older values, so the reserved actor line is not fully uploaded. The captured
VDP has 37 distinct CRAM words and 52 nonzero entries. Determine why the late
palette update leaves those 13 entries stale, then compare live actor colors
and the other room-2 spawns/events. The PCE source remains a static state with
synthetic inputs; live VCE capture, area-3 controls, and full area-4 coverage
are still open. STG1A is not complete. After it is, follow the PCE phase order
STG2A, STG2B, STG2C, STG3A, STG3B, STG4A, STG4B, STG4C, STG5A, checking H40
320×240 and the 64-color limit in each phase.

## STG1A room-2 palette marker follow-up — 4 Dec 2026

A temporary PAL diagnostic ISO used the correct `stg1a-room2-palette-marker.cue`,
and its extracted `STAGE1A.MMD` contains the direct write probe after the map-6
palette-switch call. The source probe has been removed again. At PAL frame 3522,
the RAM snapshot reads map index 6 and script tick 613; palette-cache entry 63
still reads `0x01B6`, and the VBlank palette-copy flag is clear after the frame.
The address is valid: an existing STG2C capture shows its direct write to the
same cache entry as `0x0AAA`. The marker result therefore does not isolate
whether the switch branch ran or a later write replaced it; the actor palette
remains unresolved. Keep the three-line background result, but do not count the
actor line as validated.

Next: capture a diagnostic build with its matching symbol map and inspect RAM
around the exact update-608 switch, then compare actor pixels and CRAM against
gameplay evidence from Mednafen. Preserve the current 100% background match for
PCE updates 608–611 / PAL frames 3519–3522. Other room-2 spawns/events, area-3
controls, full area-4 coverage, and a live STG1A VCE reference remain open.

### Área 4: CRAM e quadros da saída — 4 de dezembro de 2026

Li as 64 entradas da CRAM após cada um dos 310 quadros PAL 2390–2699 do ISO
EU/PAL `valis3-stg1a-yalign-20261204.iso`. Os 198 quadros PAL 2390–2587 da
comparação anterior com o PCE saíram pixel a pixel iguais na recaptura.
O último update PCE com imagem válida é 237. O 238 entra no carregador de CD.

A área 4 em 320×240 usa 28–32 cores RGB por quadro. A CRAM tem 47 valores
distintos e 59 entradas diferentes de zero. As 64 entradas conferem com
`stage1a_room3_type2_pal.bin` do PAL 2390 ao 2635. O quadro 2636 troca 49
entradas e passa a ter 55 valores distintos. A área seguinte ainda usa
256×224 e chega a 52 cores RGB visíveis. Falta uma captura VCE de gameplay
PCE para comparar a paleta ao vivo entre os sistemas.

| PAL na recaptura | Imagem |
|---:|---|
| 2599 | Último quadro completo da área 4 |
| 2600 | O módulo troca para STG2A. A imagem ainda tem parte da área 4 e o padrão de transição |
| 2601–2622 | Padrão de transição, ainda em 320×240 |
| 2623 | Tela preta em 256×240 |
| 2624–2635 | Cenário da STG2A em 256×224 durante 12 quadros com a CRAM anterior |
| 2636 | Nova CRAM. A captura ainda mostra cores das duas paletas |
| 2637 | Personagem e HUD |
| 2652 | Primeiros inimigos visíveis |

Essa recaptura parte de um registro STG1A recuperado em cópia privada da BRAM.
Na captura anterior a troca de módulo ocorreu no PAL 2602, e a personagem e o
HUD apareceram no 2655. A causa da variação entre execuções segue em aberto.
[Resumo da verificação](../build/stg1a-vram-layout-20261204/exit-control-audit-20261204-r1/area4-exit/verified-summary.json)

### Área 3: retorno do controle na entrada da área 4 — 4 de dezembro de 2026

No replay PCE, o update 1027 muda o ID da sala de 2 para 3 com `$21=$04`.
Seguir rodando apenas `$42D8` mantém o bloqueio até o update 1050. Em duas
repetições com o inicializador da próxima sala chamado logo após o 1027, ele
zera `$21` e restaura X=32. No primeiro update após inicializar, o 1028 na
contagem do probe, RIGHT já altera a velocidade `$24B9` de 0 para 4. A primeira
diferença de posição aparece no 1031, quarto update da área 4: X=33 com RIGHT
e X=32 no neutro. A chamada separada ao inicializador é uma intervenção do
probe, portanto o índice 1031 pertence à contagem sintética.

No ISO PAL de três linhas de fundo, o contador da área 3 atinge 1027 no quadro
3867. A personagem reaparece na SAT em 3870. O primeiro deslocamento visível
causado por RIGHT ocorre em 3873, com X do primeiro sprite em 25 px contra
24 px no replay neutro. Até 3872, a posição e a imagem das duas rotas coincidem
na janela capturada. [Trace PCE](../build/stg1a-vram-layout-20261204/exit-control-audit-20261204-r1/area3-pce-control.json) ·
[Comparação PAL](../build/stg1a-vram-layout-20261204/exit-control-audit-20261204-r1/area3-pal-control-r2.json)

### STG1A — alvos da onda do botão II — 4 de dezembro de 2026

No PCE, a rotina `$C41C` examina os slots 0–15, ou 0–23 com `$21 & $80`.
O teste em `$C428` exclui atores com `$23F2 & $40` antes de medir a
sobreposição da onda em `$C446` ou aplicar dano em `$C795`. Os atores de
roteiro observados são Type 16 e 17 na área 2, com classe `$D0`, e Type 19,
20 e 22 na área 3, com classes `$50`, `$50` e `$54`. Ao esperar na área 2,
o Type 16 vira Type 18 no update 216, com classe `$40`. Os seis tipos ocupam
slots 21–23. O probe alinha uma onda disparada pelo botão II ao centro de
colisão de cada ator e repete a chamada com a varredura ampliada e a classe
intacta. Nessa segunda rodada, os seis tipos chegaram ao filtro `$C428` e
saíram antes da sobreposição, com HP e estado idênticos. O Type 2 chegou a `$C446`
e `$C795` com classes `$80` e `$00`, e caiu de 2 para 0 HP nos dois casos.

As rotas com e sem II coincidiram até a troca de área nos updates 483, 108 e
1027, e pelos 260 updates da espera na área 2. A rota da área 1 passou sem
atores ativos. Em 1300 updates da rota da
área 4, o Type 2 foi o único tipo ativo observado. O port continua aplicando
a colisão da onda ao Type 2. O rastreio parte do save estático e cobre as
rotas descritas no probe.
[Rastreio PCE](../build/stg1a-actor-action-pal-20261204/pce-targets.json) ·
[Probe PCE](../tools/probe_stg1a_wave_targets.py)

O Mega CD europeu foi testado em Genesis Plus GX a 49,701 Hz. Em execuções
independentes retomadas de cópias da BRAM, oito pulsos de A/C por área
preservaram o estado dos atores e o HP da personagem em relação ao controle.
As sequências continuaram a avançar e os 18 quadros amostrados
coincidiram entre as execuções. O controle positivo na área 4 registrou o
acerto carregado no quadro 2742, com HP 20 → 17 no Type 2 de diagnóstico.
O teste de espera dessa build incluiu a janela que corresponde ao Type 18
no PCE, quando o port ainda mantinha o Type 16 nesse trecho.
[Teste das áreas 2 e 3](../build/stg1a-actor-action-pal-20261204/pal-event-cases-extended/pal-event-actions.json) ·
[Controle Type 2](../build/stg1a-actor-action-pal-20261204/type2-positive/action.json)

### STG1A — transformação Type 16 → Type 18 na área 2 — 4 de dezembro de 2026

Na rota de espera do PCE, o Type 18 entra no update 216, com o quadro 52,
e o Type 17 sai da lista de sprites. Os quadros 52–59 duram dois updates cada.
O movimento vertical acelera de 0,5 a 2,5 px por update. O Type 18 sai da
lista de sprites a partir do update 283, e sua atualização congela no 334.
O port segue essa sequência e mantém o ator no roteiro, fora da colisão da
onda. Ao entrar na área, o módulo restaura os dois atores ao estado inicial.
[Rastreio PCE](../build/stg1a-type18-eu-pal-20261204/pce-area2-wait.json)

Os oito quadros usam os 64 tiles 1077–1140, além dos 240 tiles já carregados
para os eventos da área. A transferência do banco foi dividida na fronteira
de 128 KiB da Word RAM para reproduzir integralmente os 304 tiles na VRAM.
Na transformação, a CRAM altera só os índices 59–61. Os 64 pixels opacos do
primeiro sprite conferem com o raster PAL após quantização RGB.

Em Genesis Plus GX com BIOS europeia, 49,701 Hz e 320×240, o contador chega
a 216 no PAL 2564. A SAT e a tela passam a mostrar Type 18 no PAL 2565, na
posição `(176, 8)`, e o último quadro visível é o 2620. Nove pulsos alternados
de A/C antes, durante e após a transformação preservaram os 38 PNGs, os 128
estados amostrados e o HP. A sala não gera uma onda com esses pulsos. O
controle positivo na área 4 tirou 3 HP do Type 2. O handoff para STG2A e o
Continue a frio também passaram no mesmo disco.
[Teste PAL](../build/stg1a-type18-eu-pal-20261204/pal-event-test-final/pal-event-actions.json) ·
[VDP](../build/stg1a-type18-eu-pal-20261204/vdp-check-final/vdp-state.json) ·
[Raster](../build/stg1a-type18-eu-pal-20261204/vdp-check-final/screen-pixels.json)

### STG1A — comparação visual da área 2 até o update 240 — 4 de dezembro de 2026

O replay da espera capturou os 240 updates no PCE e comparou 200 quadros PAL
com a cadência 6:5, partindo da primeira aparição do Type 17 em cada build.
A referência do PCE agora lê primeiro o byte alto de cada palavra de sprite
e recorta sprites que cruzam a origem da tela. A comparação usa o recorte
comum 256×224 e quantiza RGB para três bits por canal.

A nova build desenha Valis 8 px à esquerda e 24 px acima da build anterior,
com as coordenadas de movimento intactas. As peças vazias da personagem foram
retiradas da SAT. A seleção de cores por índice do Type 16 reaproveita as
quatro linhas de CRAM. Esse ator passou de 68,03% para 84,69% de cores exatas
no atlas. O banco de eventos usa os 393 tiles 837–1229. No replay, a carga
máxima foi 304 px e 13 sprites por linha, dentro dos limites H40.

No recorte completo, a coincidência passou de 97,03% para 99,37%. Nas regiões
SAT com normalização por cor, passou de 82,35% para 97,73%. O fundo permaneceu
em 100%. Os 117.000 pixels de Valis conferiram e os 1.289 pixels opacos do
Type 18 conferiram nos 21 quadros PAL desde o update 216. A primeira aparição
foi no PAL 2567. As diferenças residuais são aproximações de cor dos Types
16 e 17. A CRAM conferiu com o pack nas duas fases da sequência.

Os testes de A/C para o Type 18 e da passagem para STG2A com Continue a frio
passaram nessa build europeia em Genesis Plus GX a 49,701 Hz e 320×240.
O carregamento nessa build desloca a cadência de entrada da área 4 em dois
quadros PAL. Com o replay de combate realinhado, as 56 amostras de estado
coincidiram com a build anterior e a onda carregada voltou a tirar 3 HP.
[Comparação por quadro](../build/stg1a-area2-compare-20261204/verified/comparison.csv) ·
[Comparação visual](../build/stg1a-area2-compare-20261204/verified/comparacao-area2.png) ·
[Cores residuais](../build/stg1a-area2-compare-20261204/verified/residual-colors.json)

### STG1A — Valis em movimento na área 2 — 4 de dezembro de 2026

O replay alterna RIGHT e LEFT, mantém a câmera fixa e percorre X=32–97.
Os 200 quadros PAL 2386–2585 foram pareados com a referência PCE até o
update 240. O teste de inversão do PCE confirmou que velocidades pequenas
passam pelo passo de quatro unidades em `$24B9`. O port passou a usar os
limiares da área 2, e a diferença máxima de X caiu de 6 px para 0 nos 200
pares. Valis estava se deslocando para a esquerda quando o Type 18 apareceu.

A composição H40 provou que o cenário cobre todos os pixels do HUD de
Plane B nessa área e deixa toda a linha 1 disponível. O Type 16 usa essa
linha, e o Type 17 usa principalmente a linha 2. O pack preserva os índices
que aparecem no cenário e nos sprites de Valis. A carga caiu de 393 para
222 tiles, com pico de 144 px e seis sprites por linha nos quadros medidos.
Os 64 índices de CRAM conferiram com os recursos antes e depois da troca.

O Type 16 passou de 260.900 para 311.949 pixels coincidentes em 311.949.
O Type 17 passou de 66.827 para 88.462 em 88.462, e o Type 18 confirmou
1.289/1.289 em 21 quadros. A troca foi no update 216 e ficou visível no
PAL 2565. O recorte comum 256×224 foi de 98,19% para 99,36%, com todo o
resíduo dentro dos limites SAT de Valis, principalmente nos passos.
Quatro pulsos de A/C na rota em movimento deixaram os 200 PNGs e os 200
estados de VDP idênticos aos do controle. STG2A e Continue também passaram.
[CSV](../build/stg1a-area2-movimento-20261204/verified/comparison.csv) ·
[Relatório](../build/stg1a-area2-movimento-20261204/verified/report.json) ·
[Rota com A/C](../build/stg1a-area2-movimento-20261204/attack-while-moving.json)

### STG1A — poses e posição das peças de Valis na área 2 — 4 de dezembro de 2026

A caminhada do PCE repete `44, 45, 41, 42, 43, 41` em `8, 8, 6, 8, 8, 6`
updates. A sequência continua nas inversões e durante os passos subpixel,
enquanto a velocidade horizontal permanece diferente de zero. Ao parar,
volta à pose 40. A pose 41 usa peças de 16 px a X−8. As demais poses de
caminhada usam peças de 32 px a X−16, com alturas e offsets Y por peça.
O port usa 128 tiles a partir do ID 1059 para as seis poses e envia as
peças à SAT na ordem do PCE.

A sequência bateu nos 240 updates PCE. Nos 200 pares PAL de 2387–2586,
bateram as peças, a orientação e as posições em todos os quadros, incluindo
174 quadros de caminhada. Foram 94.484/94.484 pixels opacos coincidentes
na caminhada, contra 47.598 antes da correção. No recorte comum 256×224,
foram 11.468.800/11.468.800 pixels após quantização RGB. O Type 18 aparece
no PAL 2566, no update 216, com Valis na pose 41 para a esquerda em X=68.
Quatro pulsos alternados de A/C mantiveram os 200 PNGs e estados do VDP.
O handoff e o Continue a frio passaram no mesmo CUE EU/PAL.
[CSV](../build/stg1a-area2-passos-20261204/walk-frame-comparison.csv) ·
[Comparação de poses](../build/stg1a-area2-passos-20261204/comparacao-passos.png) ·
[Relatório](../build/stg1a-area2-passos-20261204/walk-report.json)

### STG1A — pulo e queda de Valis até a área 3 — 4 de dezembro de 2026

A rota PCE inclui um pulo sustentado para a direita, um pulo curto para
a esquerda e uma queda pelo buraco. A subida usa três peças da pose 46.
A queda usa quatro peças da pose 47, com offsets espelhados pelo eixo de
Valis. Ao sair da borda andando, a pose da caminhada fica congelada até
a velocidade vertical chegar a 16. Num pulo, a pose de queda entra com
velocidade 2. A velocidade de descida continua a subir enquanto o passo
vertical fica limitado a cinco pixels. A aterrissagem corrige os pés no
update seguinte à chegada ao piso. O suporte da borda esquerda vale até
X=132 e é consultado antes do avanço horizontal da rodada.

Na build europeia, os 182 quadros PAL visíveis da área 2, de 2388 a 2569,
coincidiram na SAT e nos 10.436.608 pixels do recorte 256×224, após a
quantização RGB. O Type 18 aparece no PAL 2567, no update 216. A entrada na área 3 corresponde ao
update 220 do PCE, em X=155 e Y=368. O PAL preserva a última SAT da área 2
no 2570 enquanto carrega a área seguinte. A área 3 aparece no quadro 2571,
e o contador do roteiro avança no 2572. O mesmo disco passou a regressão
de eventos e o Continue a frio.
[Comparação quadro a quadro](../build/stg1a-area2-ar-20261204/air-frame-comparison.csv) ·
[Comparação das poses](../build/stg1a-area2-ar-20261204/comparacao-pulo-queda.png) ·
[Relatório](../build/stg1a-area2-ar-20261204/air-report.json)

### STG1A — correção da cache de paleta pela pilha — 4 de dezembro de 2026

A hipótese registrada no follow-up do marcador foi resolvida. A chamada à API
da BIOS e o arquivo de paleta estavam corretos. O stack do 68000 começava em
`$FFFD00` e crescia em direção à cache da BIOS (`$FFFB80–$FFFC00`). A rotina
de desenho dos eventos da área 2 usava profundidade suficiente para sobrescrever
as últimas 13 palavras da cache, índices 51–63.

O módulo STG1A agora usa `stage1a_init.s`: executa `BASIC_INIT`, guarda o SP
recebido, move a pilha de execução para `$FFF500` dentro da RAM reservada ao
módulo e restaura o SP original quando `main` retorna. A build EU/PAL
`build/stg1a-room2-safe-stack-pal.iso` foi reproduzida no Genesis Plus GX a
49,701 Hz. Nos PAL 3518–3522, as 64 palavras da cache da BIOS conferem com
`stage1a_room2_script_pal_late.bin`. As capturas são 320×240 e usam 44–47
cores RGB distintas por quadro.

Depois de excluir o HUD e as regiões SAT do PCE e do Mega Drive, os updates
PCE 608–611 contra PAL 3519–3522 mantêm 100% de acordo no fundo:
38.368/38.368, 37.744/37.744, 37.744/37.744 e 37.712/37.712 pixels. Os
As capturas e a comparação estão em
[`stg1a-room2-safe-stack-pal-replay-r2`](../build/stg1a-room2-safe-stack-pal-replay-r2/)
e [`stg1a-room2-safe-stack-pal-comparison-r3`](../build/stg1a-room2-safe-stack-pal-comparison-r3/).
O VDP foi serializado no mesmo replay em
[`vdp-snapshots.json`](../build/stg1a-room2-safe-stack-pal-vdp-r1/vdp-snapshots.json).

### STG1A — sprites de Valis alinhados ao PCE — 4 de dezembro de 2026

As entradas de movimento agora caem nos updates PCE 13, 68, 128 e 195. A
captura PAL correspondente vai de 2388 a 2587 e cobre 240 updates PCE na
cadência 6:5. No recorte 256×224 e após quantização RGB de três bits, os 200
quadros completos, o fundo e as regiões de sprites coincidiram em 100%.
Valis conferiu em 109.694/109.694 pixels; Types 16–18 também conferiram por
inteiro. Isso confirma o posicionamento das peças no replay sincronizado.
[Comparação](../build/stg1a-room1-walk-compare-r5-20261204/comparacao-area2.png) ·
[Relatório](../build/stg1a-room1-walk-compare-r5-20261204/report.json)

O banco de Valis contém 160 tiles e inclui caminhada, salto e queda. A rota
deste replay foi iniciada no save estático da STG1A com entradas sintéticas;
não é captura ao vivo de gameplay PCE no Mednafen.

STG1A continua aberto para fechar a trajetória de câmera pós-dano e obter
evidência PCE ao vivo para a VCE e os atores fora da rota.

### STG1A — recaptura NTSC da área 4 e saída para STG2A — 5 de dezembro de 2026

Usei a ISO US/NTSC acima, a BIOS v1.00 fornecida pelo usuário (SHA-256
`779B09A46C25AE2B1493E0EC7E1AAF4B5963AA2E13B3AA1378B2CE5CCCCCA2E9`) e Genesis
Plus GX a 59,923 Hz. A entrada da
área 4 ocorre no quadro 3662. Os quadros 3663–3899 correspondem, em sequência
1:1, aos updates PCE 1–237 do trace da área 4. A personagem mantém posição e
pose em 237/237 pares. Cenário e personagem coincidem em 13.308.237/13.308.237
pixels do recorte comum 256×224, após quantização RGB de três bits. A área
continua renderizada em 320×224; o comparador usa 256 pixels de largura para
avaliar a parte compartilhada com o PCE.

O Type 2 aparece em 97 pares ativos: posição, dimensão, orientação e quadro da
SAT conferem em 97/97. A paleta original tem diferenças de valores RGB, mas a
remapagem usada pelo port coincide nos 25.562 pixels opacos do inimigo; sem a
remapagem, coincidem 6.264. O cenário do trecho capturado usa no máximo 47
valores distintos nas 64 entradas de CRAM (46 não nulos), com 32 cores RGB
visíveis no máximo. O VDP reporta 320×224, R1=`$74` (V28) e R12=`$81` (H40).

O vídeo fica preto a partir do quadro 3903, o módulo muda para STG2A no 3922,
e a primeira imagem de STG2A aparece no 3982; a cena está completa no 4000. A
recaptura com BIOS v1.00 repetiu os mesmos quadros e métricas da captura
anterior.
O trace PCE termina na transferência de disco, portanto a comparação visual
cobre STG1A, não os quadros de carregamento de STG2A. Captura e relatórios
locais: `build/stg1a-area4-full-20261205/ntsc-audit/release-natural-clean-us-bios`;
scripts experimentais: `build/stg1a-area4-full-20261205/ntsc-audit`.

As ações de área 4 também passaram com essa BIOS. Contato parado: HP 24→22 e
90 ticks de invulnerabilidade. RUN+DOWN derrotou o Type 2 no quadro 2848 sem
acertar Valis; com HP inimigo aumentado para 20, o dash tirou 3. PCE II
carregado e rápido tiraram, respectivamente, 3 e 2 HP em diagnósticos de 20
HP. PCE II virado para longe não acertou; sem ataque, o inimigo manteve seus 2
HP e causou apenas o dano de contato; RUN+DOWN não lançou a onda e UP+A gastou
4 MP sem lançar uma onda normal. Relatórios ficam em
`combat-clean-us-bios` e `pce-ii-ntsc-*` dentro da pasta de auditoria.

As ações de A/C também não mudaram os scripts das áreas 2 e 3 na build NTSC.
O Type 18 apareceu no update-fonte 216 (quadro NTSC 2626); os 38 quadros
amostrados na área 2 e os nove da área 3 ficaram idênticos ao controle sem
botões. O replay de campanha percorreu a área 1, coletou os upgrades esperados,
passou pela saída e chegou a STG2A; Continue a frio preservou o inventário. Um
checkpoint salvo em X=86 dentro de STG2A também voltou em X=86 após reboot,
em vez do spawn padrão X=32. Artefatos: `events-clean-us-bios-r3` e
`handoff-clean-us-bios-r2` na pasta de auditoria.

### Referência PCE ao vivo — tentativa com os estados disponíveis — 5 de dezembro de 2026

O disco PCE foi localizado em `H:\Valis_3_(NTSC-J)_[TJCD0009]`. O core
Mednafen PCE Fast carregou `states/city_pce_after_boss.mednafen.gz` a 59,820 Hz
e gerou 4.200 quadros da sequência de história; o estado da máquina muda para
STG2A por volta do quadro 3612, mas as imagens são cenas narrativas e não
gameplay de STG1A. Capturas em
`build/stg1a-area4-full-20261205/ntsc-audit/pce-live-rescue-r1`.

O save estático `states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1`
é um estado Mednafen comprimido e pode ser decodificado para inspeção, mas o
core Beetle PCE Fast local rejeitou sua restauração. O Mednafen 1.32.1 abriu o
CUE; a automação da janela falhou ao ativar o emulador, então não carreguei o
slot nem capturei gameplay. VCE/CRAM em gameplay e atores fora da rota seguem
sem evidência viva.

### STG1A — animação de dano em US/NTSC — 5 de dezembro de 2026

O trace sintético iniciado no save estático confirma a sequência da área 4:
o primeiro contato ocorre no update PCE 317; as poses de dano usam os updates
318–363 (46 updates); a pose normal retorna no 364, enquanto a invulnerabilidade
continua; um segundo contato ocorre no 407 e reduz HP de 22 para 20. O trace
continua sendo uma reconstrução com entradas sintéticas, não uma gravação de
gameplay do Mednafen.

`tools/pack_stg1a_action.py` agora empacota as três sequências da área 4:
23 quadros de PCE II, 32 de RUN+DOWN e 46 de dano. O pacote ocupa 256 tiles
Genesis IDs 997–1252, tem 25 padrões de sprite, 101 quadros e 199 entradas SAT.
O início foi movido para 997 para ficar antes do Type 2 em 1280; o pacote
respeita a CRAM de 64 cores e a paleta PCE 5 mapeia sem erro para a linha 3.

A build US/NTSC compilou para
`build/valis3-stg1a-hurt-ntsc-r1.iso` (3.354.624 bytes, SHA-256
`F79F20A485E52E1FC008A6CC10983D1ECDEAD332FB71F31FF37D24E95519BD5D`). No
Genesis Plus GX a 59,923 Hz, a captura cobriu os updates correspondentes aos
quadros de imagem 2844–2934. O primeiro contato preserva HP 24→22 e inicia 90
ticks; o segundo ocorre na RAM do Mega CD no quadro 2933, reduz HP para 20 e
reinicia 90 ticks. A regressão do dash segue derrotando o Type 2 no quadro 2848
e causando 3 de dano. Capturas, traces PCE e comparação ficam em
`build/stg1a-area4-full-20261205/ntsc-audit/combat-hurt-clean-us-bios-r3`,
`pce-post-damage-source-r5` e `action-hurt-r1`.

A revisão quadro a quadro encontrou duas causas no pacote inicial: a extração
lia os pixels de cada palavra VRAM do PCE na ordem horizontal errada, e o flip
da captura virada para a esquerda era reaplicado no Mega Drive. O empacotador
agora decodifica bit 15 primeiro, normaliza as imagens para a direita e ajusta
os offsets para o flip de runtime acontecer uma vez.

A build experimental US/NTSC r3 mede 3.354.624 bytes (SHA-256
`71A948D31E7ED12E757378FD98B10E36EFFF583BC5190692CF87EEA4015040A9`). A paleta
PCE 5 continua mapeada sem erro para a CRAM 3: 51.641/51.641 pixels do pacote
foram remapeados exatamente. A 59,923 Hz, o teste de combate passou novamente:
contato 24→22 HP, segundo contato na RAM do Mega CD no quadro 2933 (22→20 HP) e
RUN+DOWN derrotando o Type 2 no quadro 2848 com 3 de dano.

A auditoria pareou os 46 updates PCE 318–363 com os quadros Mega CD 2845–2890
(offset +2527). As máscaras-fonte conferem em 23.052/23.052 pixels. O offset
de melhor correspondência é (0,0) nos 46 updates; 38 quadros também têm todos
os pixels do jogador exatos no alvo. Nos updates 348–355, um efeito claro
adicional sobrepõe parte da personagem: o alvo mantém 20.932/23.052 pixels na
CRAM 3 e 19.820/23.052 pixels são exatos no total. Como os saves fornecidos não
incluem gameplay STG1A, ainda não confirmei se esse efeito sobreposto também
aparece no PCE. Relatório: `build/stg1a-area4-full-20261205/ntsc-audit/damage-pixel-audit-r1.json`;
comparação visual: `build/stg1a-area4-full-20261205/ntsc-audit/damage-crop-pairs-r3.png`.

A posição dos sprites de dano está alinhada em todos os 46 updates. A STG1A
continua aberta para explicar esse efeito nos oito quadros, obter evidência PCE
ao vivo da VCE/CRAM e verificar atores fora da rota medida. Fechar essas lacunas
antes da revisão final da STG1A e seguir depois a ordem de fases do PCE.
