"""Package a MODE1/2048 Sega CD data track and separate Red Book WAV files."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import wave


def msf(frames):
    return "%02d:%02d:%02d" % (frames // 4500, frames // 75 % 60, frames % 75)


def package(iso, out, audio_source, tracks):
    with iso.open("rb") as stream:
        header = stream.read(16)
    if iso.stat().st_size % 2048 or header != b"SEGADISCSYSTEM  ":
        raise ValueError("Expected a sector-aligned Sega CD data image")
    available = {int(p.stem[6:]): p for p in audio_source.glob("track_[0-9][0-9].wav")}
    nums = sorted(available) if tracks == "all" else [int(n) for n in tracks.split(",")]
    if not nums or len(nums) > 98 or len(set(nums)) != len(nums):
        raise ValueError("Invalid audio track selection")
    validated = []
    for number in nums:
        path = available[number]
        with wave.open(str(path), "rb") as wav:
            samples = wav.getnframes()
            if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth(), wav.getcomptype()) != (2, 44100, 2, "NONE") or not samples or samples % 588:
                raise ValueError(f"{path}: expected sector-aligned 44.1 kHz stereo CD-DA PCM")
        validated.append((number, path, samples))
    out.parent.mkdir(parents=True, exist_ok=True)
    target_iso = out.with_suffix(".iso")
    if iso.resolve() != target_iso.resolve():
        shutil.copyfile(iso, target_iso)
    cue = [f'FILE "{target_iso.name}" BINARY', "  TRACK 01 MODE1/2048", "    INDEX 01 00:00:00"]
    manifest = {"source_iso": str(iso), "data_tracks": 1, "audio_tracks": []}
    cursor = iso.stat().st_size // 2048
    for disc_track, (number, source, samples) in enumerate(validated, 2):
        # Some drives/cores resolve the next FILE relative to the previously
        # opened track. Basenames in one directory work with both CUE parsers.
        wav = out.parent / f"{out.name}_track_{number:02}.wav"
        if not wav.exists() or not os.path.samefile(source, wav):
            # Write through a temporary file so repackaging cannot overwrite
            # an existing hard-linked source file.
            with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as temp:
                temp_path = Path(temp.name)
            try:
                shutil.copyfile(source, temp_path)
                os.replace(temp_path, wav)
            finally:
                temp_path.unlink(missing_ok=True)
        relative = wav.relative_to(out.parent).as_posix()
        cue += [f'FILE "{relative}" WAVE', f"  TRACK {disc_track:02d} AUDIO",
                "    PREGAP 00:02:00", "    INDEX 01 00:00:00"]
        cursor += 150
        manifest["audio_tracks"].append(dict(disc_track=disc_track, pce_track=number,
            seconds=round(samples / 44100, 3), index01="00:00:00", disc_lba=cursor, wav=relative))
        cursor += samples // 588
    out.with_suffix(".cue").write_bytes(("\r\n".join(cue) + "\r\n").encode("ascii"))
    out.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{out.with_suffix('.cue')} contains 1 data track and {len(nums)} audio tracks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("tracks", default="all", nargs="?")
    parser.add_argument("--audio-dir", type=Path, default=Path("build/extracted/retail_audio/wav"))
    args = parser.parse_args()
    package(args.iso, args.out, args.audio_dir, args.tracks)
