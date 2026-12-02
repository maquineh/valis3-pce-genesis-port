"""Validate native video resources and bind each scene to a disc module."""
import json
from pathlib import Path
import re
import struct
import sys


def generate(resources, audio_manifest, build):
    pcm = (resources / 'stg1a_attack_sfx.bin').read_bytes()
    if len(pcm) < 3 or len(pcm) > 8192 or pcm[-2:] != b'\0\xff' or 255 in pcm[:-1]:
        raise ValueError('Invalid native Stage 1A attack PCM')
    rows = [', '.join(f'0x{value:02x}' for value in pcm[i:i+24])
            for i in range(0, len(pcm), 24)]
    (build / 'src' / 'stage1a_sfx_data.h').write_text(
        'static const unsigned char stage1a_attack_pcm[] = {\n    ' +
        ',\n    '.join(rows) + '\n};\n')
    names = ["stg1a_play"] + json.loads((resources / "index.json").read_text())
    names += json.loads((resources / "terrain_index.json").read_text())
    if not 1 <= len(names) <= 254 or len(set(names)) != len(names):
        raise ValueError("Invalid scene index")
    tracks = json.loads(audio_manifest.read_text())["tracks"]
    track_numbers = {track["pce_track"]: n for n, track in enumerate(tracks, 2)}
    disc_names = []
    for i, name in enumerate(names):
        if not re.fullmatch(r"[a-zA-Z0-9_]+", name):
            raise ValueError(f"Invalid scene name {name}")
        meta = json.loads((resources / f"{name}.json").read_text())
        width, height, tiles = (meta[k] for k in ("screen_cols", "screen_rows", "tiles"))
        raw = {k: (resources / f"{name}_{k}.bin").read_bytes()
               for k in ("tiles", "maps", "pal", "sat")}
        terrain = meta.get("map_format") == "pce_metatiles"
        if not 0 < tiles < 1536 or len(raw["tiles"]) != 32 * tiles:
            raise ValueError(f"{name}: tile range overlaps the reserved blank tile or planes")
        if not (0 < width <= 32768 and 0 < height <= 32768 and meta["screens"] == 1):
            raise ValueError(f"{name}: invalid map dimensions")
        if len(raw["pal"]) != 128 or any(w & ~0xEEE for w, in struct.iter_unpack(">H", raw["pal"])):
            raise ValueError(f"{name}: invalid native CRAM")
        if not terrain and (len(raw["maps"]) != width * height * 2 or
                            any((w & 0x7ff) >= tiles for w, in struct.iter_unpack(">H", raw["maps"]))):
            raise ValueError(f"{name}: invalid row-major tile map")
        if len(raw["sat"]) % 8 or len(raw["sat"]) > 64 * 8:
            raise ValueError(f"{name}: invalid H32 sprite table")
        camera_x, camera_y = meta.get("camera_x", 0), meta.get("camera_y", 0)
        if not (0 <= camera_x <= max(0, width-32) and 0 <= camera_y <= max(0, height-28)):
            raise ValueError(f"{name}: camera outside map")
        audio = track_numbers[meta["pce_audio_track"]] if meta.get("pce_audio_track") else 0
        number = f"{i + 1:03}"
        disc_names.append(f"s{number}.mmd")
        assembly = [".section .rodata"]
        for symbol, value in (("tile_count", tiles), ("width", width), ("height", height),
                              ("sat_words", len(raw["sat"]) // 2), ("format", int(terrain)),
                              ("audio", audio), ("initial_x", camera_x), ("initial_y", camera_y)):
            assembly += [f".global scene_{symbol}", f"scene_{symbol}: .word {value}"]
        if "hud_tiles" in meta:
            assembly += [".global scene_hud_tile_count",
                         f"scene_hud_tile_count: .word {meta['hud_tiles']}"]
        for symbol, index in (("next", i + 1), ("previous", i - 1)):
            assembly += [f".global scene_{symbol}", f"scene_{symbol}: .byte {index % len(names) + 1}"]
        for symbol, suffix in (("tiles", "tiles"), ("palette", "pal"), ("map_words", "maps"), ("sat", "sat")):
            assembly += [".balign 2", f".global scene_{symbol}", f"scene_{symbol}:",
                         f'.incbin "{(resources / f"{name}_{suffix}.bin").as_posix()}"']
        for symbol in meta.get("native_blobs", []):
            assembly += [".balign 2", f".global stage1a_{symbol}", f"stage1a_{symbol}:",
                         f'.incbin "{(resources / f"{name}_{symbol}.bin").as_posix()}"']
        (build / "src" / f"scene_{number}.s").write_text("\n".join(assembly) + "\n")
    files = ["IPX.MMD", *(n.upper() for n in disc_names)]
    header = ",\n".join(f'  "{n};1"' for n in files)
    (build / "src/scene_files.h").write_text("static char const * const filenames[] = {\n" + header + "\n};\n")
    (build / "scenes.mk").write_text("SCENE_MODULES := " + " ".join("disc/" + n for n in disc_names) + "\n")


if __name__ == "__main__":
    generate(*(Path(a).resolve() for a in sys.argv[1:]))
