"""Boot the SGDK scene disc and check the US BIOS TOC, pad transitions and CD-DA."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

from verify_sgdk_iso import directory


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bcd(value):
    return 16 * (value // 10) + value % 10


def check_toc(state, spx, tracks):
    # Locate sub-CPU PRG RAM using the executable actually loaded at $10000.
    # Genesis Plus GX stores native 16-bit words; the BIOS table contains
    # BCD absolute MSF (150-sector lead-in included), then the BCD track ID.
    signature = array("H")
    signature.frombytes(spx[:256])
    if sys.byteorder == "little":
        signature.byteswap()
    pos = state.find(signature.tobytes())
    require(pos >= 0x10000, "Sub-CPU SPX was not found in the running machine")
    start = pos - 0x10000
    words = array("H")
    words.frombytes(state[start:start + 0x20000])
    if sys.byteorder == "little":
        words.byteswap()
    ram = words.tobytes()
    require(ram[0x5e90:0x5e92] == bytes((1, len(tracks)+1)), "CDBSTAT first/last track mismatch")
    for entry in tracks:
        track = entry["disc_track"]
        lba = entry["disc_lba"] + 150
        expected = bytes((bcd(lba // 4500), bcd(lba // 75 % 60), bcd(lba % 75), bcd(track)))
        slot = 0x588a + (track - 2) * 4
        require(ram[slot:slot + 4] == expected, f"BIOS TOC mismatch for audio track {track}")


def verify(cue, bios_dir, runner, out):
    require(hashlib.md5((bios_dir / "bios_CD_U.bin").read_bytes()).hexdigest()
            == "2efd74e3232ff260e371b99f84024f7f", "TOC decoding requires the US model 1 BIOS")
    iso = cue.with_suffix(".iso").read_bytes()
    root = iso[16 * 2048 + 156:]
    entries = directory(iso, struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])
    count = sum(n.startswith("S") and n.endswith(".MMD;1") for n in entries)
    require(count >= 8, "Expected seven captures followed by the first terrain module")
    tracks = json.loads(cue.with_suffix(".json").read_text())["audio_tracks"]
    require(len(tracks) == 54, "Expected the complete 54-track soundtrack")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=out, prefix="real-cd-"))
    events = {300: 8, 306: 0, 660: 8, 666: 0, 3060: 128, 3075: 0}
    for i in range(count):
        frame = 1100 + 300 * i
        events.update({frame: 8, frame + 5: 0})
    inputs = run / "input.txt"
    inputs.write_text("".join(f"{frame} {mask:x}\n" for frame, mask in sorted(events.items())))
    final = 1260 + 300 * count
    subprocess.run([str(runner), str(cue), str(bios_dir), "900", str(final),
                    str(run/"disc.wav"), str(run/"last.ppm"), str(inputs), str(run)], check=True)
    check_toc((run/"000900.state").read_bytes(), entries["SPX.SMD;1"], tracks)
    seen = []
    for frame in range(900, final + 1, 60):
        ram = (run / f"{frame:06}.ram").read_bytes()
        scene = ram[0xf500 + (sys.byteorder == "little")]
        if not seen or seen[-1] != scene:
            seen.append(scene)
    require(seen == [*range(1, count+1), 1], f"Wrong scene sequence {seen}")
    before = (run/"003000.ppm").read_bytes()
    after = (run/"003120.ppm").read_bytes()
    require(before != after, "D-pad right did not move the first terrain viewport")
    with wave.open(str(run/"disc.wav"), "rb") as wav:
        pcm = array("h")
        pcm.frombytes(wav.readframes(2 * wav.getframerate()))
        if sys.byteorder != "little":
            pcm.byteswap()
        require(len(pcm) > 0 and min(pcm) < 0 < max(pcm), "First scene CD-DA is silent")
    result = {"iso_sha256": hashlib.sha256(iso).hexdigest(), "bios_audio_tracks": len(tracks),
              "scene_sequence": seen, "first_scene_pcm_range": [min(pcm), max(pcm)],
              "terrain_frame_3000_sha256": hashlib.sha256(before).hexdigest(),
              "terrain_frame_3120_sha256": hashlib.sha256(after).hexdigest()}
    (run/"result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Verified all {count} scenes, panning and {len(tracks)} BIOS TOC entries. Evidence: {run}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cue", type=Path)
    parser.add_argument("bios_dir", type=Path)
    parser.add_argument("runner", type=Path, help="md_oracle linked with Genesis Plus GX")
    parser.add_argument("--out", type=Path, default=Path("build/extracted/sgdk_runtime"))
    args = parser.parse_args()
    verify(args.cue.resolve(), args.bios_dir.resolve(), args.runner.resolve(), args.out.resolve())
