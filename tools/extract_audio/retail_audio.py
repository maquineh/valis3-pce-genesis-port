"""Extract the retail Valis III CD-DA and match saved CD drive buffers to it."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from valis_toc import TOC, CUE
from pce_state import parse_sections

SECTOR = 2352


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def extract_track(track, out, encoder):
    src = Path(CUE).parent / track["file"]
    start = track["index1"] * SECTOR
    if src.stat().st_size % SECTOR or start >= src.stat().st_size:
        raise ValueError(f"Invalid audio sector range in {src}")
    length = src.stat().st_size - start
    number = track["track"]
    target = out / "wav" / f"track_{number:02}.wav"
    source_hash = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        wav = Path(temp) / target.name
        with src.open("rb") as source, wave.open(str(wav), "wb") as writer:
            writer.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            source.seek(start)
            for block in iter(lambda: source.read(1 << 20), b""):
                source_hash.update(block)
                writer.writeframesraw(block)
        with wave.open(str(wav), "rb") as reader:
            h = hashlib.sha256()
            for block in iter(lambda: reader.readframes(65536), b""):
                h.update(block)
            if h.digest() != source_hash.digest() or reader.getnframes() != length // 4:
                raise ValueError(f"PCM verification failed for {src}")
        wav.replace(target)
    result = dict(pce_track=number, file=src.name, index01_sector=track["index1"],
                  program_sectors=length // SECTOR, sample_frames=length // 4,
                  pcm_sha256=source_hash.hexdigest(), wav=target.relative_to(out).as_posix())
    if encoder:
        ogg = out / "ogg" / target.with_suffix(".ogg").name
        with tempfile.TemporaryDirectory(dir=ogg.parent) as temp:
            tmp = Path(temp) / ogg.name
            subprocess.run([encoder, "-nostdin", "-loglevel", "error", "-i", str(target),
                            "-c:a", "libvorbis", "-q:a", "6", str(tmp)], check=True)
            subprocess.run([encoder, "-nostdin", "-loglevel", "error", "-xerror", "-i",
                            str(tmp), "-f", "null", "-"], check=True)
            tmp.replace(ogg)
        result.update(ogg=ogg.relative_to(out).as_posix(), ogg_sha256=file_digest(ogg))
    return result


def read_preview_and_drive(raw):
    data = gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw
    sections = parse_sections(data)
    size, width, height = struct.unpack_from("<III", data, 20)
    if (size & 0x7fffffff) != len(data) or not width or not height:
        raise ValueError("Invalid Mednafen state or preview length")
    drive = {name: field[2] for name, field in sections["CDRM"].items()}
    return width, height, data[32:32 + width * height * 3], drive


def extract_capture(state, out):
    raw = state.read_bytes()
    width, height, rgb, drive = read_preview_and_drive(raw)
    state_hash = digest(raw)
    preview = out / "frames" / f"{state_hash[:16]}.ppm"
    preview.write_bytes(f"P6\n{width} {height}\n255\n".encode("ascii") + rgb)
    # read_sec advances after the drive fetches the sector. Compare the entire
    # serialized stereo sample buffer with the physical BIN before labeling it.
    if len(drive["read_sec"]) != 4 or len(drive["cdda.CDDASectorBuffer"]) != SECTOR:
        raise ValueError(f"Unexpected CD drive state layout in {state}")
    disc_sector = int.from_bytes(drive["read_sec"], "little") - 1
    status = int.from_bytes(drive["cdda.CDDAStatus"], "little", signed=True)
    result = dict(state=state.as_posix(), state_sha256=state_hash, cd_status=status,
                  disc_sector=disc_sector, pce_track=None, width=width, height=height,
                  rgb_sha256=digest(rgb), preview=preview.relative_to(out).as_posix())
    for t in TOC:
        sector = disc_sector - t["file_sector"]
        if t["mode"] == "AUDIO" and t["index1"] <= sector < t["sectors"]:
            with (Path(CUE).parent / t["file"]).open("rb") as src:
                src.seek(sector * SECTOR)
                block = src.read(SECTOR)
            if block == drive["cdda.CDDASectorBuffer"]:
                result.update(pce_track=t["track"], file_sector=sector, sector_sha256=digest(block))
            break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/extracted/retail_audio"))
    parser.add_argument("--ogg", action="store_true", help="also encode and decode-check Ogg Vorbis")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    out = args.output
    for folder in (["wav", "frames", "ogg"] if args.ogg else ["wav", "frames"]):
        (out / folder).mkdir(parents=True, exist_ok=True)
    cue = Path(CUE)
    tracks = [extract_track(t, out, args.ffmpeg if args.ogg else None)
              for t in TOC if t["mode"] == "AUDIO"]
    states = sorted(Path().glob("*.mc*")) + sorted(Path("states").glob("*.mc*"))
    captures = [extract_capture(p, out) for p in states]
    manifest = dict(cue=cue.as_posix(), cue_sha256=file_digest(cue), tracks=tracks, captures=captures)
    with tempfile.NamedTemporaryFile(dir=out, suffix=".json", mode="w", encoding="utf-8", delete=False) as tmp:
        json.dump(manifest, tmp, indent=2)
        tmp.write("\n")
    Path(tmp.name).replace(out / "manifest.json")
    print(f"{len(tracks)} retail tracks, {sum(t['sample_frames'] for t in tracks)} stereo sample frames")
    print(f"{sum(c['pce_track'] is not None for c in captures)}/{len(captures)} saved CD buffers matched; {out / 'manifest.json'}")


if __name__ == "__main__":
    main()
