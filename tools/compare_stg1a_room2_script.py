#!/usr/bin/env python3
"""Compare all captured PCE room-2 script frames with the packed MD BAT states."""
import bisect
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "build/stg1a-review-20261203/full-frames/room2"
GFX = ROOT / "game/res/gfx"
REPORT = GFX / "stage1a_room2_script.json"
OUTPUT = ROOT / "build/stg1a-review-20261203/full-frames/room2/script-comparison"
WIDTH, HEIGHT = 256, 224
MAP_COLUMNS, MAP_ROWS = 40, 32


def md_rgb(word):
    return tuple(((word >> shift) & 7) * 255 // 7 for shift in (1, 5, 9))


def load_target_tiles():
    state_tiles = (GFX / "stage1a_state_tiles.bin").read_bytes()
    actors = (GFX / "stage1a_state_actors.bin").read_bytes()
    script_tiles = (GFX / "stage1a_room2_script_tiles.bin").read_bytes()
    script_meta = json.loads((GFX / "stage1a_room2_script.json").read_text())
    script_tile_base = int(script_meta["new_tile_base"])
    atlas = bytearray(state_tiles)
    atlas.extend(actors)
    if len(atlas) != 836 * 32:
        raise ValueError("STG1A actor atlas does not end at tile 836")
    atlas.extend(bytes(32))
    if len(atlas) > script_tile_base * 32:
        raise ValueError("room-2 script tiles overlap the actor/blank atlas")
    if len(atlas) < script_tile_base * 32:
        atlas.extend(bytes(script_tile_base * 32 - len(atlas)))
    atlas.extend(script_tiles)
    return bytes(atlas)


def render_map(map_data, tiles, palette):
    entries = struct.unpack(f">{MAP_COLUMNS * MAP_ROWS}H", map_data)
    image = Image.new("RGB", (MAP_COLUMNS * 8, MAP_ROWS * 8), md_rgb(palette[0]))
    pixels = image.load()
    cache = {}
    for y in range(MAP_ROWS):
        for x in range(MAP_COLUMNS):
            entry = entries[y * MAP_COLUMNS + x]
            if entry & 0x1800:
                raise ValueError("script map has unsupported flip/priority bits")
            tile_index = entry & 0x07FF
            palette_line = (entry >> 13) & 3
            key = tile_index, palette_line
            decoded = cache.get(key)
            if decoded is None:
                tile = tiles[tile_index * 32:tile_index * 32 + 32]
                if len(tile) != 32:
                    raise ValueError(f"script tile {tile_index} is missing from the MD atlas")
                decoded = []
                for py in range(8):
                    for px in range(8):
                        packed = tile[py * 4 + (px >> 1)]
                        color = packed >> 4 if (px & 1) == 0 else packed & 15
                        decoded.append(md_rgb(palette[palette_line * 16 + color]))
                cache[key] = decoded
            for py in range(8):
                for px in range(8):
                    pixels[x * 8 + px, y * 8 + py] = decoded[py * 8 + px]
    return image.crop((0, 0, 320, 240))


def mismatch_count(source, target):
    left, right = source.tobytes(), target.tobytes()
    return sum(left[i:i + 3] != right[i:i + 3]
               for i in range(0, len(left), 3))


def overlay_script_sprites(image, update, sprite_manifest, sprite_tiles, palette):
    output = image.copy()
    pixels = output.load()
    for sprite in sprite_manifest:
        if sprite["update"] != update:
            continue
        start = sprite["tile_offset"] * 32
        tile_bytes = sprite_tiles[start:start + 16 * 32]
        if len(tile_bytes) != 16 * 32:
            raise ValueError("captured script sprite tiles are incomplete")
        for y in range(32):
            for x in range(32):
                tile_index = (x // 8) * 4 + (y // 8)
                row_offset = (y & 7) * 4
                packed = tile_bytes[tile_index * 32 + row_offset + ((x & 7) >> 1)]
                color = packed >> 4 if (x & 1) == 0 else packed & 15
                px, py = sprite["x"] + x, sprite["y"] + y
                if color and px < image.width and py < image.height:
                    pixels[px, py] = md_rgb(palette[48 + color])
    return output


def main():
    metadata = json.loads(REPORT.read_text())
    source_updates = metadata["first_source_updates"]
    maps = (GFX / "stage1a_room2_script_maps.bin").read_bytes()
    map_bytes = MAP_COLUMNS * MAP_ROWS * 2
    if len(maps) != len(source_updates) * map_bytes:
        raise ValueError("script map data does not match its state manifest")
    palette_resource = (GFX / "stage1a_room2_pal.bin").read_bytes()
    room2_palette = struct.unpack(">64H", palette_resource[2:])
    script_palette_resource = (GFX / "stage1a_room2_script_pal.bin").read_bytes()
    script_palette = struct.unpack(">64H", script_palette_resource[2:])
    intro_palette_resource = (GFX / "stage1a_room2_script_intro_pal.bin").read_bytes()
    intro_palette = struct.unpack(">64H", intro_palette_resource[2:])
    sprite_report = json.loads((GFX / "stage1a_room2_script_sprites.json").read_text())
    sprite_tiles = (GFX / "stage1a_room2_script_sprites.bin").read_bytes()
    tiles = load_target_tiles()
    palette_switch = metadata["palette_switch_map_index"]
    rendered_maps = [
        render_map(maps[i * map_bytes:(i + 1) * map_bytes], tiles,
                   room2_palette if i < palette_switch else script_palette)
        for i in range(len(source_updates))]
    trace = json.loads((CAPTURE / "trace.json").read_text())["traces"]
    target_dir = OUTPUT / "mega-drive-320x240"
    target_dir.mkdir(parents=True, exist_ok=True)

    keyframes = set(source_updates) | {1, 2, 4, 5, 6, 7, 8, 9, 1027}
    comparisons = []
    frames_for_contact = []
    for row in trace:
        update = row["source_update"]
        if update == 0:
            continue
        map_index = max(0, bisect.bisect_right(source_updates, update) - 1)
        target_full = rendered_maps[map_index]
        if update <= sprite_report["restore_room_palette_update"]:
            target_full = overlay_script_sprites(
                target_full, update, sprite_report["entries"], sprite_tiles,
                intro_palette)
        target_full.save(target_dir / f"frame_{update:04d}.png")
        source = Image.open(CAPTURE / "pce-320x240" /
                            f"frame_{update:04d}.png").convert("RGB")
        if source.size != (WIDTH, HEIGHT):
            raise ValueError(f"unexpected PCE viewport at update {update}")
        mismatch = mismatch_count(source, target_full.crop((0, 0, WIDTH, HEIGHT)))
        comparisons.append({
            "source_update": update,
            "map_index": map_index,
            "camera_y_12_4_raw": row["camera_y_12_4_raw"],
            "pce_sat_entries": row["source_sat_entries"],
            "compared_pixels": WIDTH * HEIGHT,
            "color_mismatches": mismatch,
            "mismatch_percent": round(100 * mismatch / (WIDTH * HEIGHT), 4),
        })
        if update in keyframes:
            frames_for_contact.append((update, source.copy(),
                                       target_full.crop((0, 0, WIDTH, HEIGHT))))

    row_height = HEIGHT + 24
    contact = Image.new("RGB", (WIDTH * 2, row_height * len(frames_for_contact)),
                        (16, 16, 20))
    draw = ImageDraw.Draw(contact)
    for index, (update, source, target) in enumerate(frames_for_contact):
        top = index * row_height
        contact.paste(source, (0, top + 20))
        contact.paste(target, (WIDTH, top + 20))
        draw.text((4, top + 3),
                  f"Update {update}: PCE 256x224 | MD 320x240 crop",
                  fill="white")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    contact.save(OUTPUT / "frame-comparison.png")

    total_mismatches = sum(row["color_mismatches"] for row in comparisons)
    result = {
        "status": "exact" if total_mismatches == 0 else "mismatch",
        "room": 2,
        "pce_source": str(CAPTURE / "trace.json"),
        "mega_drive_source": "software-rendered Plane A maps plus extracted source-sprite patches",
        "mega_drive_emulator_capture": False,
        "md_script_map_states": len(source_updates),
        "source_state_change_updates": source_updates,
        "pce_size": [WIDTH, HEIGHT],
        "mega_drive_size": [320, 240],
        "compared_overlap_size": [WIDTH, HEIGHT],
        "capture_frames": len(comparisons),
        "compared_pixels": len(comparisons) * WIDTH * HEIGHT,
        "color_mismatches": total_mismatches,
        "mismatch_percent": round(
            100 * total_mismatches / (len(comparisons) * WIDTH * HEIGHT), 4),
        "script_sprite_patches": len(sprite_report["entries"]),
        "script_sprite_tiles": len(sprite_tiles) // 32,
        "script_sprite_palette_colors": len(sprite_report["sprite_palette_colors_rgb"]),
        "md_script_sprite_overlay": True,
        "comparison": "PCE outer-loop renders versus matching 68000 BAT states and extracted intro sprites",
        "frames": comparisons,
    }
    (OUTPUT / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items()
                      if key != "frames"}, indent=2))


if __name__ == "__main__":
    main()
