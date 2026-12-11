#!/usr/bin/env python3
"""Compare every captured PCE viewport with the packed STG1A MD stream map."""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CAPTURES = {
    0: ROOT / "build/stg1a-review-20261203/live-stream/room0-full-sweep",
    2: ROOT / "build/stg1a-review-20261203/live-stream/room2-full-sweep-vram",
    3: ROOT / "build/stg1a-review-20261203/live-stream/room3-full-sweep-vram",
}
DEFAULT_GFX = ROOT / "game/res/gfx"


def md_rgb(word):
    return tuple(((word >> shift) & 7) * 255 // 7 for shift in (1, 5, 9))


def render_view(column_major_map, tiles, palette, map_columns, map_rows,
                camera_x, camera_y, width, height):
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    for y in range(height):
        world_y = camera_y + y
        row = world_y >> 3
        for x in range(width):
            world_x = camera_x + x
            column = world_x >> 3
            if column >= map_columns or row >= map_rows:
                pixels[x, y] = md_rgb(palette[0])
                continue
            entry = column_major_map[column * map_rows + row]
            if entry & 0x1800:
                raise ValueError("stream map uses an unsupported tile flip/priority")
            tile = entry & 0x07FF
            line = (entry >> 13) & 3
            px = world_x & 7
            py = world_y & 7
            packed = tiles[tile * 32 + py * 4 + (px >> 1)]
            color_index = packed >> 4 if (px & 1) == 0 else packed & 15
            pixels[x, y] = md_rgb(palette[line * 16 + color_index])
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--room", type=int, choices=(0, 2, 3), default=0)
    parser.add_argument("--capture-dir", type=Path)
    parser.add_argument("--gfx-dir", type=Path, default=DEFAULT_GFX)
    args = parser.parse_args()

    capture_dir = args.capture_dir or DEFAULT_CAPTURES[args.room]
    summary = json.loads((capture_dir / "summary.json").read_text())
    if summary["room"] != args.room:
        raise ValueError("capture room does not match --room")
    updates = json.loads((capture_dir / "source-updates.json").read_text())
    raw_map = (args.gfx_dir / f"stage1a_room{args.room}_stream_map.bin").read_bytes()
    source_map = json.loads((capture_dir / "streamed-map-cells.json").read_text())
    columns = max(cell["x"] for cell in source_map["cells"]) + 1
    rows = max(cell["y"] for cell in source_map["cells"]) + 1
    if len(raw_map) != columns * rows * 2:
        raise ValueError("packed map dimensions do not match the PCE stream capture")
    plane = struct.unpack(f">{columns * rows}H", raw_map)
    tiles = (args.gfx_dir / "stage1a_state_tiles.bin").read_bytes()
    raw_palette = (args.gfx_dir / f"stage1a_room{args.room}_pal.bin").read_bytes()
    if len(raw_palette) != 130 or raw_palette[:2] != bytes((0, 63)):
        raise ValueError("invalid Mega Drive CRAM resource")
    palette = struct.unpack(">64H", raw_palette[2:])
    camera_axis = summary["sweep_axis"]
    camera_index = 0 if camera_axis == "x" else 1
    camera_span_pixels = abs(
        summary["camera_final_12_4"][camera_index] -
        summary["camera_initial_12_4"][camera_index]) // 16
    if camera_axis == "x":
        visible_columns = min(columns, camera_span_pixels // 8 + 32)
        visible_rows = min(rows, 28)
    else:
        visible_columns = min(columns, 32)
        visible_rows = min(rows, camera_span_pixels // 8 + 28)

    records = []
    previews = []
    target_dir = capture_dir / "mega-drive-320x240"
    target_dir.mkdir(parents=True, exist_ok=True)
    for update in updates:
        frame = update["source_update"]
        source_path = capture_dir / "pce-viewport-256x224" / f"frame_{frame:04d}.png"
        source = Image.open(source_path).convert("RGB")
        if source.size != (256, 224):
            raise ValueError(f"unexpected PCE frame size at update {frame}: {source.size}")
        camera_x = (update["camera_x_12_4"] -
                    summary["camera_initial_12_4"][0]) // 16
        camera_y = (update["camera_y_12_4"] -
                    summary["camera_initial_12_4"][1]) // 16
        target = render_view(plane, tiles, palette, columns, rows,
                             camera_x, camera_y, 320, 240)
        target.save(target_dir / f"frame_{frame:04d}.png")
        source_crop = target.crop((0, 0, 256, 224))
        source_bytes, target_bytes = source.tobytes(), source_crop.tobytes()
        mismatch = sum(source_bytes[offset:offset + 3] !=
                       target_bytes[offset:offset + 3]
                       for offset in range(0, len(source_bytes), 3))
        records.append({
            "source_update": frame,
            "camera_x_pixels": camera_x,
            "compared_pixels": 256 * 224,
            "color_mismatches": mismatch,
        })
        previews.append((frame, source.copy(), target))

    preview_indices = {round(index * (len(previews) - 1) / 4)
                       for index in range(5)}
    previews = [frame for index, frame in enumerate(previews)
                if index in preview_indices]

    out_dir = capture_dir / "stream-map-comparison"
    out_dir.mkdir(parents=True, exist_ok=True)
    montage = Image.new("RGB", (576, len(previews) * 260), (16, 16, 20))
    draw = ImageDraw.Draw(montage)
    for index, (frame, source, target) in enumerate(previews):
        top = index * 260
        montage.paste(source, (0, top + 18))
        montage.paste(target, (256, top + 18))
        draw.text((4, top + 2),
                  f"Update {frame}: PCE 256x224 | Mega Drive 320x240",
                  fill="white")
    montage.save(out_dir / "frame-comparison.png")

    mismatches = sum(row["color_mismatches"] for row in records)
    report = {
        "status": "exact" if mismatches == 0 else "mismatch",
        "room": args.room,
        "map_dimensions_cells": [columns, rows],
        "mega_drive_render_size": [320, 240],
        "compared_pce_overlap_size": [256, 224],
        "sweep_axis": camera_axis,
        "capture_updates": len(records),
        "compared_pixels": sum(row["compared_pixels"] for row in records),
        "color_mismatches": mismatches,
        "validated_world_columns": f"0-{visible_columns - 1}",
        "lookahead_columns_not_visible_in_PCE_viewport": (
            f"{visible_columns}-{columns - 1}" if columns > visible_columns else "none"),
        "validated_world_rows": f"0-{visible_rows - 1}",
        "lookahead_rows_not_visible_in_PCE_viewport": (
            f"{visible_rows}-{rows - 1}" if rows > visible_rows else "none"),
        "frames": records,
        "comparison": "PCE 256x224 runtime viewport vs Mega Drive packed stream map at the same camera coordinate",
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "frames"}, indent=2))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
