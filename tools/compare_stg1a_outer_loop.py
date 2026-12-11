#!/usr/bin/env python3
"""Compare each PCE STG1A scripted frame with the current Mega Drive map."""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRACE = ROOT / "build/stg1a-review-20261203/full-frames/room2/trace.json"
DEFAULT_PCE = ROOT / "build/stg1a-review-20261203/full-frames/room2/pce-320x240"
DEFAULT_GFX = ROOT / "game/res/gfx"
DEFAULT_OUT = ROOT / "build/stg1a-review-20261203/full-frames/room2/comparison"
COMPARE_WIDTH, COMPARE_HEIGHT = 256, 224


def decode_palette(path):
    raw = path.read_bytes()
    if len(raw) != 130 or raw[:2] != bytes((0, 63)):
        raise ValueError(f"invalid Mega Drive palette resource: {path}")
    words = struct.unpack(">64H", raw[2:])
    return [tuple(((word >> shift) & 7) * 255 // 7
                  for shift in (1, 5, 9)) for word in words]


def build_map_image(gfx_dir, map_name, columns, rows, palette,
                    column_major=False, transparent_zero=False):
    raw_map = (gfx_dir / map_name).read_bytes()
    metadata = json.loads((gfx_dir / "stage1a_state.json").read_text())
    if len(raw_map) != columns * rows * 2:
        raise ValueError(f"packed map dimensions do not match {map_name}")
    entries = struct.unpack(f">{columns * rows}H", raw_map)
    tiles = (gfx_dir / "stage1a_state_tiles.bin").read_bytes()
    tile_cache = {}
    mode = "RGBA" if transparent_zero else "RGB"
    fill = (*palette[0], 0) if transparent_zero else palette[0]
    background = Image.new(mode, (columns * 8, rows * 8), fill)

    for y in range(rows):
        for x in range(columns):
            entry = entries[x * rows + y] if column_major else entries[y * columns + x]
            if entry & 0x1800:
                raise ValueError("stream map uses unsupported flip/priority bits")
            tile_index = entry & 0x07FF
            palette_line = (entry >> 13) & 3
            key = tile_index, palette_line
            tile_image = tile_cache.get(key)
            if tile_image is None:
                tile_base = tile_index * 32
                packed = tiles[tile_base:tile_base + 32]
                if len(packed) != 32:
                    raise ValueError(f"tile {tile_index} is outside the packed atlas")
                pixels = bytearray()
                for py in range(8):
                    for px in range(8):
                        value = packed[py * 4 + (px >> 1)]
                        index = value >> 4 if (px & 1) == 0 else value & 15
                        pixels.extend(palette[palette_line * 16 + index])
                        if transparent_zero:
                            pixels.append(0 if index == 0 else 255)
                tile_image = Image.frombytes(mode, (8, 8), bytes(pixels))
                tile_cache[key] = tile_image
            background.paste(tile_image, (x * 8, y * 8))
    return background, (columns, rows)


def current_md_view(gfx_dir, room, palette, hud_offset_y):
    metadata = json.loads((gfx_dir / "stage1a_state.json").read_text())
    room_meta = metadata["rooms"][room]
    background, dimensions = build_map_image(
        gfx_dir, f"stage1a_room{room}_map.bin", 40, 32, palette)
    if dimensions != (40, 32):
        raise ValueError("STG1A static room map must be 40x32 cells")
    hud, hud_dimensions = build_map_image(
        gfx_dir, f"stage1a_room{room}_hud.bin", 40, 4, palette,
        transparent_zero=True)
    if hud_dimensions != (40, 4):
        raise ValueError("STG1A fixed HUD map must be 40x4 cells")
    view = background.crop((0, 0, 320, 240)).convert("RGBA")
    if hud_offset_y is None:
        return view.convert("RGB"), room_meta
    overlay = Image.new("RGBA", view.size, (0, 0, 0, 0))
    top = max(0, hud_offset_y)
    source_top = max(0, -hud_offset_y)
    visible_height = min(hud.height - source_top, view.height - top)
    if visible_height > 0:
        overlay.paste(hud.crop((0, source_top, 320, source_top + visible_height)),
                      (0, top))
    return Image.alpha_composite(view, overlay).convert("RGB"), room_meta


def mismatch_count(source, target):
    source_bytes, target_bytes = source.tobytes(), target.tobytes()
    return sum(source_bytes[offset:offset + 3] != target_bytes[offset:offset + 3]
               for offset in range(0, len(source_bytes), 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, default=DEFAULT_TRACE)
    parser.add_argument("--pce-dir", type=Path, default=DEFAULT_PCE)
    parser.add_argument("--gfx-dir", type=Path, default=DEFAULT_GFX)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--room", type=int, default=2)
    parser.add_argument("--hud-offset-y", type=int, default=16,
                        help="current Plane B HUD offset used by stage1a_state.c")
    parser.add_argument("--no-hud", action="store_true",
                        help="compare the playfield without the fixed HUD overlay")
    parser.add_argument(
        "--montage-updates",
        type=lambda value: {int(item, 0) for item in value.split(",")},
        help="capture these comma-separated source updates in the comparison montage",
    )
    args = parser.parse_args()

    trace_doc = json.loads(args.trace.read_text())
    trace = trace_doc["traces"]
    palette = decode_palette(args.gfx_dir / f"stage1a_room{args.room}_pal.bin")
    hud_offset_y = None if args.no_hud else args.hud_offset_y
    md_view, room_meta = current_md_view(
        args.gfx_dir, args.room, palette, hud_offset_y)
    map_size = [40, 32]
    target_dir = args.output_dir / "mega-drive-320x240"
    target_dir.mkdir(parents=True, exist_ok=True)

    records = []
    compare_frames = []
    selected_updates = (args.montage_updates
                        if args.montage_updates is not None else
                        {1, 704, 705, 706, 814, 1027})
    initial_x = trace[0]["camera_x_12_4_raw"]
    initial_y = trace[0]["camera_y_12_4_raw"]
    for row in trace:
        update = row["source_update"]
        if update == 0:
            continue
        source_path = args.pce_dir / f"frame_{update:04d}.png"
        source_full = Image.open(source_path).convert("RGB")
        if source_full.size != (COMPARE_WIDTH, COMPARE_HEIGHT):
            raise ValueError(f"unexpected PCE render size at update {update}")
        source = source_full
        camera_x = (row["camera_x_12_4_raw"] - initial_x) // 16
        camera_y = (row["camera_y_12_4_raw"] - initial_y) // 16
        target_full = md_view
        target_full.save(target_dir / f"frame_{update:04d}.png")
        mismatch = mismatch_count(
            source, target_full.crop((0, 0, COMPARE_WIDTH, COMPARE_HEIGHT)))
        records.append({
            "source_update": update,
            "camera_x_pixels": camera_x,
            "camera_y_pixels": camera_y,
            "compared_pixels": COMPARE_WIDTH * COMPARE_HEIGHT,
            "color_mismatches": mismatch,
            "mismatch_percent": round(100 * mismatch /
                                       (COMPARE_WIDTH * COMPARE_HEIGHT), 4),
        })
        if update in selected_updates or update % 128 == 0:
            compare_frames.append((update, source, target_full.crop(
                (0, 0, COMPARE_WIDTH, COMPARE_HEIGHT))))

    rows_per_frame = COMPARE_HEIGHT + 24
    montage = Image.new("RGB", (COMPARE_WIDTH * 2, rows_per_frame * len(compare_frames)),
                        (16, 16, 20))
    draw = ImageDraw.Draw(montage)
    for index, (update, source, target) in enumerate(compare_frames):
        top = index * rows_per_frame
        montage.paste(source, (0, top + 20))
        montage.paste(target, (COMPARE_WIDTH, top + 20))
        draw.text((4, top + 3), f"Update {update}: PCE 256x224 | MD 320x240 crop",
                  fill="white")
    montage.save(args.output_dir / "frame-comparison.png")

    mismatch_total = sum(frame["color_mismatches"] for frame in records)
    report = {
        "status": "exact" if mismatch_total == 0 else "mismatch",
        "room": args.room,
        "pce_source": str(args.trace),
        "mega_drive_source": (
            "current STG1A static room map only, rendered in software"
            if args.no_hud else
            "current STG1A static room map plus fixed HUD, rendered in software"
        ),
        "mega_drive_emulator_capture": False,
        "pce_render_size": [COMPARE_WIDTH, COMPARE_HEIGHT],
        "mega_drive_render_size": [320, 240],
        "compared_overlap_size": [COMPARE_WIDTH, COMPARE_HEIGHT],
        "packed_map_cells": map_size,
        "packed_hud_cells": [40, 4],
        "md_room_metadata": room_meta,
        "md_hud_offset_y": hud_offset_y,
        "capture_frames": len(records),
        "compared_pixels": len(records) * COMPARE_WIDTH * COMPARE_HEIGHT,
        "color_mismatches": mismatch_total,
        "mismatch_percent": round(100 * mismatch_total /
                                   (len(records) * COMPARE_WIDTH * COMPARE_HEIGHT), 4),
        "frames": records,
        "pce_render_content": trace_doc.get("render_content", "unspecified"),
        "pce_input": trace_doc.get("input", {}),
        "pce_capture_scope": trace_doc.get("scope", "unspecified"),
        "comparison": "PCE full-loop source-rendered playfield versus the current Mega Drive room map rendered in software; this is not an emulator capture",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "frames"},
                     indent=2))


if __name__ == "__main__":
    main()
