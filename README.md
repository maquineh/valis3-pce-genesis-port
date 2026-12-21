# Valis III — PC Engine CD → Sega Mega CD port

Port of **Valis III** (PC Engine CD-ROM², `Valis_3_(NTSC-J)_[TJCD0009]`,
Telenet/Laser Soft, 1990) to the **Sega Mega CD**.

## Play the campaign

Open `dist/valis3_mcd.cue` with its ISO and sibling WAV files. START on CITY
plays the Japanese PC Engine prologue and Cham's opening, then hands control
to Yuko on the Mega Drive street. Cross the rooftops, hear the original boss
conversation, and defeat the cloaked boss to see the PC Engine rescue and
enter the playable STG2A coast. From the coast, climb the waterfall and cross the forest
and lake to the keep. After the boss, the route continues through the ice
castle, Nirvana Road, the cemetery, desert and caves. The two final towers
and their galleries lead to Glames and the ending.

See [Stages 2–5 and story playback](docs/campaign-validation.md) for tested
routes, region-specific results and local test requirements.

START skips the opening or rescue movie. During city gameplay it saves and
returns to the title. B jumps, A or C swings the sword, and DOWN + B performs
the slide in every phase-2 room and in the dungeon boss arena. CONTINUE loads
the gameplay checkpoint.

The [city and cinematic notes](docs/city-continuation.md) cover the source
tracks, capture timing, hardware conversion and controller-only playthrough.
The [early Stage 2 comparison](docs/stage2-comparison.md) documents the capture prototypes.

## Honest status

| Piece | State |
|---|---|
| Disc split (18 data tracks + 54 CD-DA audio tracks) | ✅ `tools/cue_split.py` |
| Original soundtrack inventory | ⚠️ `tools/audio_inventory.py` checks extracted tracks when available |
| HuC6280 disassembler + CD BIOS loader table decoded | ✅ `tools/disasm6280.py`, `tools/decode_cd_calls.py` |
| PCE → Mega Drive tile/palette/map converter | ✅ `tools/pce2md.py` |
| Mega CD build toolchain (megadev + m68k gcc + mkisofs) | ⚠️ `tools/build_megacd.ps1` requires a working Docker daemon and a locally available `megacd-build` image |
| Mega CD ISO and CD-DA disc builder | ⚠️ Build scripts provided; run `tools/verify_all.py` to check the artifacts available locally |
| Original soundtrack as CD-DA + `.cue` | ⚠️ Disc builder provided; the soundtrack files and final disc must be present locally |
| Original PCM effects (sword, jump, hit, magic) | ✅ Packed from the commercial PCE/Genesis captures; `tools/test_city_sfx.py` finds both banks in PCM RAM |
| Original PCE HUD item icons | ✅ `tools/pack_pce_icons.py`; captured CRAM remains unchanged |
| Stages 2–5 | Playable through the ending. See the [campaign test matrix](docs/campaign-validation.md). |
| Title screen | ✅ Original PC Engine logo and menu captures combined with an interactive selector; CONTINUE restores the last saved prototype scene (`docs/title-capture.md`) |
| HuC6280 CPU core + VDC/VCE + CD BIOS shim | ✅ `tools/test_cpu.py` (16/16 PASS) |
| **Real System Card v3.0 boot (unshimmed)** | ✅ New Game reaches and executes track-20 `ACT0`; the extended run stops at `$20D8` on opcode `$0B` before any `STG` read. See `docs/bios-boot-progress.md` for verified sector ranges. |
| Stage 1 module | Playable city through the boss, with PCE opening, encounter dialogue, rescue and STG2A handoff |

## Stage data

The ten STG data blocks span five acts. The conversion tools combine local
disc data with a Mednafen checkpoint to run the PCE room initializer and
recover map cells, actor tables and frame data. For examples, see
`tools/probe_phase3b.py`, `tools/probe_phase4_floor.py` and `tools/pack_road.py`.

The separate System Card boot investigation is documented in
[BIOS boot progress](docs/bios-boot-progress.md). The Mega CD campaign
uses its own module transitions.

## Where things are

- `tools/` – extraction, conversion and build tools (Python 3).
- `game/` – the Mega CD source (megadev project: `src/`, `res/`, `makefile`).
- `dist/` – destination for the generated disc image, cue, soundtrack WAVs,
  and manifest; these artifacts may not be present in a fresh checkout.
- `docs/` – all findings, including the honest gaps.

## Build

Extract the original disc first. The extractor supports a CUE that references
one raw image or multiple BIN files; the generated audio is used by the disc
builder. Data tracks remain in their source sector format, so raw MODE1/2352
tracks retain their headers and are not interchangeable with headerless dumps.

```powershell
py -3 tools/cue_split.py "PATH\TO\Valis III (Japan).cue" build/extracted
```

With Docker running and the `megacd-build` toolchain image installed locally:

```powershell
powershell -ExecutionPolicy Bypass -File tools/build_megacd.ps1
py -3 tools/mcd_make_disc.py build/valis3.iso dist/valis3_mcd all
py -3 tools/verify_all.py
```

### Native Windows alternative

`tools/build_megacd_native.ps1` builds the same data ISO without Docker or
WSL. The tested dependencies are Git for Windows; the Windows binaries in
[SGDK v2.11](https://github.com/Stephane-D/SGDK/releases/tag/v2.11) (GCC
13.2); [Megadev](https://github.com/drojaazu/megadev) at commit
`7a7246c14b845ad2f1bd3c7d73afb04cf67d83ef`; and xorriso 1.5.2. The tested
Windows xorriso executable and its Cygwin DLLs are a
[third-party Windows build](https://github.com/PeyTy/xorriso-exe-for-windows),
commit `9236798071b26ab7032cd82b4a5635fcf7c1409c`.

The current machine has these dependencies under `%TEMP%`, where they may be
removed by the operating system. They can be restored with:

```powershell
git clone https://github.com/drojaazu/megadev.git "$env:TEMP\valis-megadev"
git -C "$env:TEMP\valis-megadev" checkout 7a7246c14b845ad2f1bd3c7d73afb04cf67d83ef
curl.exe -L --fail -o "$env:TEMP\valis-sgdk.7z" https://github.com/Stephane-D/SGDK/releases/download/v2.11/sgdk211.7z
New-Item -ItemType Directory -Force "$env:TEMP\valis-sgdk" | Out-Null
tar -xf "$env:TEMP\valis-sgdk.7z" -C "$env:TEMP\valis-sgdk"
git clone https://github.com/PeyTy/xorriso-exe-for-windows.git "$env:TEMP\valis-xorriso"
git -C "$env:TEMP\valis-xorriso" checkout 9236798071b26ab7032cd82b4a5635fcf7c1409c
powershell -ExecutionPolicy Bypass -File tools/build_megacd_native.ps1
```

The tested SGDK archive has SHA-256
`5cc704b7e3a15183c33e721a1d7f84c067cf78808754556d03bb14764df51437`.
For dependencies installed elsewhere, pass `-Megadev`, `-Sgdk` and `-Xorriso`
with their full paths; the last parameter is the path to `xorriso.exe`.
The Megadev path cannot contain spaces. Build logs, modules and ELF symbols
are kept under `build/native-artifacts/`. After building, run the disc builder
and verifier shown above.
