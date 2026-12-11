#!/usr/bin/env python3
"""Compare one captured STG1A PCE frame with a Mega Drive runtime frame.

HUD rows and source SAT bounds are excluded. RGB output is normalized by
mapping each source RGB color to its most common same-coordinate Mega Drive
RGB value in the eligible pixels, matching the current route-comparison
method. The report preserves the normalization table for review.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from PIL import Image, ImageDraw

from render_pce_state import sprite_size


def load_trace_row(path, source_update):
    document = json.loads(path.read_text(encoding="utf-8"))
    for row in document["traces"]:
        if row.get("source_update") == source_update:
            return row
    raise ValueError(f"trace has no source update {source_update}")


def comparison_mask(width, height, row, hud_bottom):
    mask = bytearray(width * height)
    for y in range(min(height, hud_bottom)):
        mask[y * width:(y + 1) * width] = b"\x01" * width

    for sprite in row.get("source_sat", []):
        sprite_width, sprite_height, _ = sprite_size(sprite["attributes"])
        left, top = sprite["screen_x"], sprite["screen_y"]
        x0, y0 = max(0, left), max(0, top)
        x1, y1 = min(width, left + sprite_width), min(height, top + sprite_height)
        for y in range(y0, y1):
            start = y * width + x0
            mask[start:start + (x1 - x0)] = b"\x01" * (x1 - x0)
    return mask


def rgb_pixels(image):
    raw = image.tobytes()
    return list(zip(raw[0::3], raw[1::3], raw[2::3]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pce-frame", required=True, type=Path)
    parser.add_argument("--mega-frame", required=True, type=Path)
    parser.add_argument("--pce-trace", required=True, type=Path)
    parser.add_argument("--source-update", required=True, type=int)
    parser.add_argument("--output-prefix", required=True, type=Path)
    parser.add_argument("--hud-bottom", type=int, default=45,
                        help="exclude PCE rows from 0 through this value")
    args = parser.parse_args()

    source = Image.open(args.pce_frame).convert("RGB")
    target_full = Image.open(args.mega_frame).convert("RGB")
    if source.size != (256, 224):
        parser.error(f"PCE frame must be 256x224, got {source.size}")
    if target_full.width < source.width or target_full.height < source.height:
        parser.error("Mega Drive frame must be at least 256x224")
    target = target_full.crop((0, 0, source.width, source.height))
    row = load_trace_row(args.pce_trace, args.source_update)
    mask = comparison_mask(source.width, source.height, row, args.hud_bottom)
    source_pixels = rgb_pixels(source)
    target_pixels = rgb_pixels(target)

    pairs = Counter(
        (source_pixels[index], target_pixels[index])
        for index, excluded in enumerate(mask) if not excluded)
    mapping = {}
    for (source_rgb, target_rgb), count in pairs.items():
        previous = mapping.get(source_rgb)
        if previous is None or count > previous[1]:
            mapping[source_rgb] = (target_rgb, count)

    mismatches = bytearray(len(mask))
    compared = 0
    match_count = 0
    for index, excluded in enumerate(mask):
        if excluded:
            continue
        compared += 1
        normalized = mapping[source_pixels[index]][0]
        if normalized == target_pixels[index]:
            match_count += 1
        else:
            mismatches[index] = 1

    matched_rgb = Image.new("RGB", source.size, (0, 0, 0))
    matched_pixels = matched_rgb.load()
    for index, excluded in enumerate(mask):
        x, y = index % source.width, index // source.width
        if excluded:
            matched_pixels[x, y] = (64, 64, 64)
        elif mismatches[index]:
            matched_pixels[x, y] = (255, 24, 160)

    panel = Image.new("RGB", (source.width * 3, source.height + 24),
                      (16, 16, 20))
    draw = ImageDraw.Draw(panel)
    labels = ("PCE source", "Mega Drive crop", "normalized mismatches")
    for index, label in enumerate(labels):
        draw.text((index * source.width + 4, 4), label, fill="white")
    panel.paste(source, (0, 24))
    panel.paste(target, (source.width, 24))
    panel.paste(matched_rgb, (source.width * 2, 24))

    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    image_path = args.output_prefix.with_suffix(".png")
    json_path = args.output_prefix.with_suffix(".json")
    panel.save(image_path)
    match_percent = 100 * match_count / compared if compared else 0.0
    report = {
        "source_update": args.source_update,
        "pce_frame": str(args.pce_frame),
        "mega_drive_frame": str(args.mega_frame),
        "pce_dimensions": list(source.size),
        "mega_drive_dimensions": list(target_full.size),
        "compared_dimensions": list(source.size),
        "hud_bottom_exclusive": args.hud_bottom,
        "source_sat_entries_masked": len(row.get("source_sat", [])),
        "masked_pixels": sum(mask),
        "compared_pixels": compared,
        "matching_pixels": match_count,
        "mismatching_pixels": compared - match_count,
        "match_percent": round(match_percent, 4),
        "normalization": "most common same-coordinate Mega Drive RGB per PCE source RGB",
        "normalization_colors": {
            "%02X%02X%02X" % source_rgb: {
                "mega_drive_rgb": list(target_rgb),
                "eligible_pair_count": count,
            }
            for source_rgb, (target_rgb, count) in sorted(mapping.items())
        },
        "comparison_image": str(image_path),
    }
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key != "normalization_colors"}, indent=2))


if __name__ == "__main__":
    main()
