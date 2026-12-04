#!/usr/bin/env python3
"""Pack the visible STG1A room-2 intro sprites from the PCE frame trace.

The static gameplay save produces a short, deterministic sprite animation in
the real PCE outer loop. This packer extracts only pixels that differ from the
matching captured BAT frame, preserving the final source composition exactly.
"""
import json
import struct
from pathlib import Path

from PIL import Image

from compare_stg1a_room2_script import (
    CAPTURE, GFX, MAP_COLUMNS, MAP_ROWS, load_target_tiles, md_rgb, render_map,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = GFX
SCRIPT_META = GFX / "stage1a_room2_script.json"
SPRITE_SIZE = 32
SLOT_REGIONS = {
    "top": (152, 184, 0, 64),
    "left": (14, 46, 192, 224),
    "right": (62, 94, 192, 224),
}
SLOT_ORDER = ("top", "left", "right")


def rgb_to_md(rgb):
    levels = {level * 255 // 7: level for level in range(8)}
    try:
        r, g, b = (levels[channel] for channel in rgb)
    except KeyError as exc:
        raise ValueError(f"source sprite color {rgb} is not a 3-bit PCE/MD color") from exc
    return (r << 1) | (g << 5) | (b << 9)


def pack_sprite(pixels):
    """Pack one 32x32 Genesis sprite in column-first 8x8 tile order."""
    output = bytearray()
    for tile_x in range(0, SPRITE_SIZE, 8):
        for tile_y in range(0, SPRITE_SIZE, 8):
            for y in range(tile_y, tile_y + 8):
                for x in range(tile_x, tile_x + 8, 2):
                    output.append((pixels[y][x] << 4) | pixels[y][x + 1])
    return output


def main():
    script_meta = json.loads(SCRIPT_META.read_text())
    sprite_tile_base = (int(script_meta["new_tile_base"]) +
                        int(script_meta["new_tile_count"]))
    map_bytes = MAP_COLUMNS * MAP_ROWS * 2
    maps = (GFX / "stage1a_room2_script_maps.bin").read_bytes()
    if len(maps) < map_bytes:
        raise ValueError("run tools/pack_stg1a_room2_script.py first")
    palette_data = (GFX / "stage1a_room2_pal.bin").read_bytes()
    room_palette = struct.unpack(">64H", palette_data[2:])
    base_map = maps[:map_bytes]
    base_render = render_map(base_map, load_target_tiles(), room_palette).crop(
        (0, 0, 256, 224))
    trace = json.loads((CAPTURE / "trace.json").read_text())["traces"]
    updates = (1, 4, 5, 6, 7, 8)
    candidates = {}
    all_colors = set()
    for update in updates:
        source = Image.open(CAPTURE / "pce-320x240" /
                            f"frame_{update:04d}.png").convert("RGB")
        if source.size != (256, 224):
            raise ValueError(f"unexpected PCE capture size at update {update}")
        grouped = {name: [] for name in SLOT_ORDER}
        unmatched = []
        for y in range(224):
            for x in range(256):
                color = source.getpixel((x, y))
                if color == base_render.getpixel((x, y)):
                    continue
                slot = next((name for name in SLOT_ORDER
                             if SLOT_REGIONS[name][0] <= x < SLOT_REGIONS[name][1]
                             and SLOT_REGIONS[name][2] <= y < SLOT_REGIONS[name][3]),
                            None)
                if slot is None:
                    unmatched.append((x, y))
                    continue
                grouped[slot].append((x, y, color))
                all_colors.add(color)
        if unmatched:
            raise ValueError(f"update {update}: unclassified PCE sprite pixels {unmatched[:8]}")
        candidates[update] = {
            name: points for name, points in grouped.items() if points
        }

    if not all_colors:
        raise ValueError("the captured updates contain no sprite pixels")
    if len(all_colors) > 15:
        raise ValueError(f"the intro sprite palette needs {len(all_colors)} colors")
    color_words = {color: rgb_to_md(color) for color in all_colors}
    palette_index = {
        color: index for index, color in enumerate(sorted(all_colors), start=1)
    }
    intro_palette = list(room_palette)
    intro_palette[48:64] = [0] + [color_words[color]
                                 for color in sorted(all_colors)]
    intro_palette[48 + 1 + len(all_colors):64] = room_palette[
        48 + 1 + len(all_colors):64]
    intro_palette_resource = struct.pack(">H64H", 63, *intro_palette)

    tile_data = bytearray()
    entries = []
    for update in updates:
        for name in SLOT_ORDER:
            points = candidates[update].get(name)
            if not points:
                continue
            region = SLOT_REGIONS[name]
            origin_x = region[0]
            origin_y = min(y for _, y, _ in points)
            pixels = [[0] * SPRITE_SIZE for _ in range(SPRITE_SIZE)]
            for x, y, color in points:
                px, py = x - origin_x, y - origin_y
                if not (0 <= px < SPRITE_SIZE and 0 <= py < SPRITE_SIZE):
                    raise ValueError(f"update {update}: {name} exceeds 32x32")
                pixels[py][px] = palette_index[color]
            offset = len(tile_data) // 32
            tile_data.extend(pack_sprite(pixels))
            entries.append({
                "update": update,
                "slot": name,
                "x": origin_x,
                "y": origin_y,
                "tile_offset": offset,
                "tile_count": 16,
                "visible_pixels": len(points),
            })

    expected_updates = {row["source_update"] for row in trace
                        if row["source_update"] in updates}
    if set(candidates) != expected_updates:
        raise ValueError("not all requested source update frames were available")
    tile_count = len(tile_data) // 32
    if sprite_tile_base + tile_count > 2048:
        raise ValueError("intro sprites exceed the Mega Drive VDP tile limit")

    (OUT / "stage1a_room2_script_sprites.bin").write_bytes(tile_data)
    (OUT / "stage1a_room2_script_intro_pal.bin").write_bytes(intro_palette_resource)
    asset_header = [
        "#ifndef VALIS3_STAGE1A_ROOM2_SCRIPT_SPRITES_H",
        "#define VALIS3_STAGE1A_ROOM2_SCRIPT_SPRITES_H",
        f"#define STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_BASE {sprite_tile_base}",
        f"#define STAGE1A_ROOM2_SCRIPT_SPRITE_TILE_COUNT {tile_count}",
        f"#define STAGE1A_ROOM2_SCRIPT_SPRITE_COUNT {len(entries)}",
        "#define STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE 9",
        "typedef struct { u16 update; u8 x; u8 y; u16 tile_offset; }",
        "  Stage1ARoom2ScriptSprite;",
        "static const Stage1ARoom2ScriptSprite stage1a_room2_script_sprites[STAGE1A_ROOM2_SCRIPT_SPRITE_COUNT] = {",
    ]
    asset_header.extend(
        f"  {{{entry['update']}, {entry['x']}, {entry['y']}, {entry['tile_offset']}}},"
        for entry in entries)
    asset_header.extend(("};", "#endif", ""))
    (ROOT / "game/src/stage1a_room2_script_sprites.h").write_text(
        "\n".join(asset_header))
    report = {
        "source_trace": str(CAPTURE / "trace.json"),
        "sprite_palette_colors_rgb": [list(c) for c in sorted(all_colors)],
        "sprite_palette_md_words": [color_words[c] for c in sorted(all_colors)],
        "temporary_md_palette_line": 3,
        "restore_room_palette_update": 9,
        "tile_base": sprite_tile_base,
        "tile_count": tile_count,
        "entries": entries,
        "comparison_scope": "captured PCE sprite pixels that differ from the matching background BAT render",
    }
    (OUT / "stage1a_room2_script_sprites.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps({
        "sprites": len(entries),
        "tiles": tile_count,
        "palette_colors": len(all_colors),
        "updates": sorted({e["update"] for e in entries}),
    }, indent=2))


if __name__ == "__main__":
    main()
