# PC Engine source audio and framebuffer captures

Run from the repository root with the retail 72-file CUE/BIN set unpacked in
`build/retail/`. The data track, CD-DA program area and pregap have distinct
boundaries. The source audio starts at each audio track's file-local INDEX 01
and ends at the end of that BIN.

```sh
python tools/extract_audio/retail_audio.py --ogg
```

FFmpeg with libvorbis is required for `--ogg`. Use `--ffmpeg PATH` for an
encoder outside PATH. Without `--ogg` the tool writes and verifies the WAVs
using the Python standard library. The 54 WAVs contain 132,323,520 stereo
sample frames at 44,100 Hz, 16 bits per channel. Each WAV payload is read back
and SHA-256 checked against the original BIN. The Ogg Vorbis files are lossy
listening copies. Each is decoded by FFmpeg to check for errors.

`build/extracted/retail_audio/manifest.json` records the source CUE digest,
track number, BIN, first sector, length, PCM digest and output path. Earlier
WAVs from the single-file dump have the same lengths but differ from the
retail BINs on all 54 tracks.

The manifest also records the RGB preview and CD drive buffer for each
supplied Mednafen state. The preview bytes come from the saved RGB image
starting at decompressed offset 32. PPM files keep its original dimensions.
Mednafen can resize this preview when saving, so use a core video callback
for exact running framebuffer dimensions. For the supplied 11 states, every
entire 2,352-byte `CDRM.cdda.CDDASectorBuffer` matched the retail BIN at
`CDRM.read_sec - 1`. A stopped drive can retain its last sector. Preserve
`cd_status` when interpreting `pce_track`. These matches establish which
audio was buffered at that frame. Music selection, looping and transitions
require separate gameplay observations.

## Headless capture

`tools/extract_audio/md_oracle.c` runs the specified retail CUE in a linked
libretro core with a supplied system BIOS. It saves the audio callback output
for an inclusive frame interval and the final video callback as RGB PPM,
including both background and sprites. The core determines the sample rate
and pixel format. No window or audio device is used. The reproducible source
build below requires a Linux/WSL C and C++ compiler, make and Git.

```sh
core=build/extracted/beetle-pce-libretro
out=build/extracted/retail_audio
mkdir -p "$out"
git clone https://github.com/libretro/beetle-pce-libretro.git "$core"
git -C "$core" checkout 974fe085a9842be2069afc95beaf469a90e9ae44
make -C "$core" -j4 platform=unix
cc -std=c11 -Wall -Wextra -Werror -I"$core/libretro-common/include" \
    tools/extract_audio/md_oracle.c "$core/mednafen_pce_libretro.so" -o "$out/pce_oracle"
printf '120 8\n125 0\n320 8\n325 0\n' > "$out/boot.txt"
"$out/pce_oracle" 'build/retail/Valis III (Japan).cue' . 601 2400 \
    "$out/opening.wav" "$out/opening.ppm" "$out/boot.txt"
```

The BIOS directory in this example contains `syscard3.pce`. Its measured MD5
is `38179df8f4ac870017db21ebcbf53114`. Each input row changes controller 1
on the indicated zero-based frame. The mask is hexadecimal in libretro button
order (Run = 8, I = 100, II = 1). Zero releases all buttons. A capture can use a
different script, or omit the last argument for a neutral controller.

The command above produced 1,326,846 stereo sample frames at 44,100 Hz
(sample range −15,629 to 10,280). Frame 2400 shows a red figure against a
black background, 256 × 243 with 14 distinct RGB colors. SHA-256 digests of
the PCM and RGB payloads, excluding their container headers, were
`72fb85c22ee317dc0d0111840d5c173409ade38bc5065118284ed1ff5d945e2d` and
`aff5fe9f9cb19da8aa24d12949ca358f07e718437813bec3222eae21eb5b004c`.

The source CD-DA WAVs contain original disc audio, including spoken material.
They do not by themselves identify individual PSG or ADPCM effects. A recording
of the mixed game output preserves only what the emulator played for that input
sequence. The number and identities of the game's effects remain unestablished.

## Basic attack effect

The character-0 basic attack invokes effect ID `$00` at engine `$7C3C`.
`tools/pce_input_oracle.py` can capture the retail core's audio callback with
CDDA volume set to zero. `build/pce_parity/input/sfx-attack` uses a single II
press from `room3-entry/frame-0030.state.gz`; `sfx-idle` uses the same state
with neutral input. The neutral capture was silent and the attack capture was
not. `tools/pack_stage1a_sfx.py` subtracts the control, converts the result to
mono 11,025 Hz sign/magnitude PCM and records source and output hashes in
`build/sgdk_scenes/stg1a_attack_sfx.json`. The target plays this captured
effect on the Sega CD PCM chip while CDDA continues. It is sampled source
audio, rather than a translation of the PCE PSG driver.

`tools/stage1a_sfx_trace.cs` makes paired full-disc Genesis Plus GX captures
with and without the same attack. Subtracting the baseline removes their
common CDDA mix. `tools/compare_stage1a_sfx.py` compares the resulting PCM to
the isolated source: the measured normalized correlation was 0.820, target
offset 0.91 ms, and relative gain 1.00. The mono conversion, resampling and
8-bit quantization are audible losses. This result verifies one basic attack
effect only; other attacks, enemy effects and the complete sound driver are
still outstanding.

The [Mednafen save-state writer](https://sources.debian.org/src/mednafen/1.26.1%2Bdfsg-1/src/state.cpp)
defines the preview format. The [Beetle PCE implementation](https://github.com/libretro/beetle-pce-libretro/tree/974fe085a9842be2069afc95beaf469a90e9ae44)
defines the controller mappings and the audio/video callbacks used here.
