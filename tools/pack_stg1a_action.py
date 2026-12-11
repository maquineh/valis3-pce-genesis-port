#!/usr/bin/env python3
"""Extract and remap STG1A action and damage frames from PCE traces.

The trace comes from the supplied static save with synthetic input. It is a
source-frame reconstruction, not proof of hit detection or enemy response.
"""
import argparse
import json
import struct
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from pce2md import pce_color_to_md
from pce_gfx import vce_word_to_rgb
from pce_state import decompress, parse
from pack_stage_state import pack_sprite
from pack_stg1a_event_objects_md import color_map, md_rgb
from render_pce_state import decode_sprite, sprite_size
from compare_stg1a_stream_map import render_view

DEFAULT_STATE = ROOT / "states" / (
    "Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1")
DEFAULT_TRACE = ROOT / "build/stg1a-review-20261203/action-frame-audit/pce-trace.json"
GFX = ROOT / "game/res/gfx"
ACTION_BASE = 997
TYPE2_TILE_BASE = 1280
ACTION_PALETTES = (5, 6)
SOURCE_PALETTES = (5, 6, 8)
STATIC_PATTERN = 962


def read_word_palette(path):
    data = path.read_bytes()
    if len(data) != 130:
        raise ValueError(f"invalid palette resource: {path}")
    return list(struct.unpack_from(">64H", data, 2))


def source_sprite_cram(state):
    """Use live VCE words, with the stored sprite palette 8 as a fallback.

    The supplied static save leaves VCE palette 8 zero even though the PCE
    frame renderer uses the nonzero stage sprite palette table for pattern 962.
    Palettes 5 and 6 in that table match the saved VCE exactly; palette 8 is
    retained here as a source-table-based visual candidate, not a live capture.
    """
    words = list(struct.unpack("<512H", state["color_table"][2]))
    cdram = state["CDRAM"][2]
    palette8 = struct.unpack_from("<16H", cdram, 0xA464 + 8 * 32)
    words[256 + 8 * 16:256 + 9 * 16] = palette8
    return words


def build_action(state, segments):
    cdram = state["CDRAM"][2]
    if cdram[0xA000:0xA005] != b"STG1A":
        raise ValueError("expected the static STG1A state")
    vram = state["VRAM"][2]
    # Palette 8 has a source-table fallback; live VCE palette 8 is empty in
    # this static save, so its runtime gameplay colors remain unverified.
    cram = source_sprite_cram(state)
    all_palettes = [read_word_palette(GFX / f"stage1a_room{room}_pal.bin")
                    for room in range(4)]
    # The action assets are loaded only in area 4. Other rooms may repurpose
    # their sprite CRAM slots for room-specific events.
    target_palette = all_palettes[3]

    keys = {}
    sprites = []
    source_rows = {}
    frequencies = {palette: Counter() for palette in SOURCE_PALETTES}
    trace_rows = []

    for trace_index, segment in enumerate(segments):
        trace = json.loads(segment["trace"].read_text(encoding="utf-8"))
        updates = [item for item in trace["traces"]
                   if segment["first_update"] <= item["source_update"] <=
                   segment["last_update"]]
        expected = segment["last_update"] - segment["first_update"] + 1
        if len(updates) != expected:
            raise ValueError(
                f"{segment['name']} capture must contain source updates "
                f"{segment['first_update']} through {segment['last_update']}")

        for update in updates:
            player_x = (update["player_x_12_4_raw"] -
                        update["camera_x_12_4_raw"]) / 16
            player_y = (update["player_y_12_4_raw"] -
                        update["camera_y_12_4_raw"]) / 16
            frame_items = []
            allowed_palettes = segment.get("palettes", SOURCE_PALETTES)
            canonicalize_horizontal = segment.get(
                "canonicalize_horizontal", False)
            for source in update["source_sat"]:
                pattern = source["pattern"]
                attr = source["attributes"]
                palette_id = attr & 0x0F
                if palette_id not in allowed_palettes:
                    continue
                width, height, _ = sprite_size(attr)
                key = (pattern, palette_id, width, height,
                       bool(attr & 0x8000), bool(attr & 0x0800),
                       canonicalize_horizontal)
                if key not in keys:
                    # The HuC6270 shifts each little-endian VRAM word from bit
                    # 15 first, so the high byte supplies the left eight pixels.
                    rows = decode_sprite(vram, pattern, attr,
                                         high_byte_first=True)
                    if len(rows) != height or len(rows[0]) != width:
                        raise ValueError(f"pattern {pattern} has unexpected dimensions")
                    if canonicalize_horizontal:
                        rows = [row[::-1] for row in rows]
                    keys[key] = len(sprites)
                    source_rows[key] = rows
                    sprites.append({
                        "pattern": pattern,
                        "pce_palette": palette_id,
                        "width": width,
                        "height": height,
                        "vertical_flip_baked": bool(attr & 0x8000),
                        "horizontal_flip_baked": bool(attr & 0x0800),
                        "high_byte_first": True,
                        "canonicalized_horizontal": canonicalize_horizontal,
                        "rows": rows,
                    })
                sid = keys[key]
                rows = source_rows[key]
                frequencies[palette_id].update(
                    pixel for row in rows for pixel in row if pixel)
                if pattern == STATIC_PATTERN:
                    continue
                item_x = int(source["screen_x"] - player_x)
                if canonicalize_horizontal:
                    item_x = -item_x - width
                frame_items.append({
                    "sprite_id": sid,
                    "x": item_x,
                    "y": int(source["screen_y"] - player_y),
                    "source_x": source["screen_x"],
                    "source_y": source["screen_y"],
                    "pce_pattern": pattern,
                    "pce_palette": palette_id,
                    "source_hflip": bool(attr & 0x0800),
                })
            trace_rows.append({
                "sequence": segment["name"],
                "trace_index": trace_index,
                "source_update": update["source_update"],
                "player_screen_x": player_x,
                "player_screen_y": player_y,
                "items": frame_items,
                "source_sat_count": update["source_sat_entries"],
                "player_action_state_243c": update["player_state"].get("$243C"),
                "player_action_counter_2390": update["player_state"].get("$2390"),
                "player_collision_window_2398": update["player_state"].get("$2398"),
            })

    mappings = {}
    palette_lines = {}
    palette_reports = {}
    for palette_id in SOURCE_PALETTES:
        source_colors = [pce_color_to_md(
            cram[256 + palette_id * 16 + index]) for index in range(16)]
        weights = [0] + [frequencies[palette_id][index]
                         for index in range(1, 16)]
        if palette_id in ACTION_PALETTES:
            line_error, negative_exact, _line, mapping = color_map(
                source_colors, target_palette[48:64] * 4, weights)
            line = 3
        else:
            line_error, negative_exact, line, mapping = color_map(
                source_colors, all_palettes[3], weights)
        mappings[palette_id] = mapping
        palette_lines[palette_id] = line
        total = sum(frequencies[palette_id].values())
        palette_reports[str(palette_id)] = {
            "target_cram_line": line,
            "source_index_to_md_slot": mapping,
            "weighted_squared_error_3bit": line_error,
            "exact_source_pixels": -negative_exact,
            "source_pixels": total,
            "exact_percent": round(100 * (-negative_exact) / total, 2)
            if total else 100.0,
        }

    packed = bytearray()
    for sprite in sprites:
        palette_id = sprite["pce_palette"]
        mapping = mappings[palette_id]
        remapped = [[mapping[value] for value in row]
                    for row in sprite["rows"]]
        sprite["md_palette_line"] = palette_lines[palette_id]
        sprite["tile_offset"] = len(packed) // 32
        sprite["tile_count"] = (sprite["width"] // 8) * (sprite["height"] // 8)
        payload = pack_sprite(remapped)
        if len(payload) != sprite["tile_count"] * 32:
            raise ValueError("packed sprite size disagrees with its dimensions")
        packed.extend(payload)

        pce_image = Image.new("RGBA", (sprite["width"], sprite["height"]),
                              (0, 0, 0, 0))
        md_image = Image.new("RGBA", (sprite["width"], sprite["height"]),
                             (0, 0, 0, 0))
        pce_pixels, md_pixels = pce_image.load(), md_image.load()
        for y, row in enumerate(sprite["rows"]):
            for x, index in enumerate(row):
                if not index:
                    continue
                pce_rgb = vce_word_to_rgb(
                    cram[256 + palette_id * 16 + index])
                md_slot = mapping[index]
                md_rgb8 = tuple(component * 255 // 7
                                for component in md_rgb(
                                    target_palette[
                                        palette_lines[palette_id] * 16 + md_slot]))
                pce_pixels[x, y] = (*pce_rgb, 255)
                md_pixels[x, y] = (*md_rgb8, 255)
        sprite["target_image"] = md_image

    return (packed, sprites, trace_rows, mappings, palette_lines,
            palette_reports, target_palette)


def source_sprite_image(state, source):
    attr = source["attributes"]
    palette_id = attr & 0x0F
    rows = decode_sprite(state["VRAM"][2], source["pattern"], attr,
                         high_byte_first=True)
    cram = source_sprite_cram(state)
    image = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    pixels = image.load()
    for y, row in enumerate(rows):
        for x, index in enumerate(row):
            if index:
                pixels[x, y] = (*vce_word_to_rgb(
                    cram[256 + palette_id * 16 + index]), 255)
    return image


def md_rgb_image(rows, palette_id, mappings, palette_lines, target_palette):
    image = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    pixels = image.load()
    for y, row in enumerate(rows):
        for x, index in enumerate(row):
            if index:
                color = target_palette[
                    palette_lines[palette_id] * 16 + mappings[palette_id][index]]
                pixels[x, y] = (*tuple(component * 255 // 7
                                       for component in md_rgb(color)), 255)
    return image


def c_header(sprites, frames, tile_count):
    area3_static = next((i for i, sprite in enumerate(sprites)
                         if sprite["pattern"] == STATIC_PATTERN), None)
    if area3_static is None:
        raise ValueError("the stable area-4 sprite pattern 962 was not captured")
    flat = []
    frame_rows = []
    for frame in frames:
        first = len(flat)
        flat.extend(frame["items"])
        frame_rows.append((first, len(flat) - first))

    pce2_indices = [index for index, frame in enumerate(frames)
                    if frame["sequence"] == "pce_ii"]
    rundown_indices = [index for index, frame in enumerate(frames)
                       if frame["sequence"] == "run_down"]
    hurt_indices = [index for index, frame in enumerate(frames)
                    if frame["sequence"] == "hurt"]
    pce2_first = pce2_indices[0] if pce2_indices else 0
    rundown_first = rundown_indices[0] if rundown_indices else len(frames)
    hurt_first = hurt_indices[0] if hurt_indices else len(frames)
    if len(flat) > 255 or len(frames) > 255:
        raise ValueError("generated C action tables exceed their 8-bit indices")

    lines = [
        "#ifndef VALIS3_STAGE1A_ACTION_ASSETS_H",
        "#define VALIS3_STAGE1A_ACTION_ASSETS_H",
        "",
        "/* Generated by tools/pack_stg1a_action.py from the PCE source trace. */",
        f"#define STAGE1A_ACTION_TILE_BASE {ACTION_BASE}",
        f"#define STAGE1A_ACTION_TILE_COUNT {tile_count}",
        f"#define STAGE1A_ACTION_SPRITE_COUNT {len(sprites)}",
        f"#define STAGE1A_ACTION_FRAME_COUNT {len(frames)}",
        f"#define STAGE1A_ACTION_ITEM_COUNT {len(flat)}",
        f"#define STAGE1A_ACTION_PCE2_FRAME_FIRST {pce2_first}",
        f"#define STAGE1A_ACTION_PCE2_FRAME_COUNT {len(pce2_indices)}",
        f"#define STAGE1A_ACTION_RUNDOWN_FRAME_FIRST {rundown_first}",
        f"#define STAGE1A_ACTION_RUNDOWN_FRAME_COUNT {len(rundown_indices)}",
        f"#define STAGE1A_ACTION_HURT_FRAME_FIRST {hurt_first}",
        f"#define STAGE1A_ACTION_HURT_FRAME_COUNT {len(hurt_indices)}",
        f"#define STAGE1A_AREA4_STATIC_SPRITE_ID {area3_static}",
        "#define STAGE1A_AREA4_STATIC_SPRITE_X 240",
        "#define STAGE1A_AREA4_STATIC_SPRITE_Y 152",
        "",
        "typedef struct { u16 tile_offset; u8 width, height, palette; } Stage1AActionAsset;",
        "typedef struct { u8 sprite_id; s16 x, y; } Stage1AActionItem;",
        "typedef struct { u8 first_item, item_count; } Stage1AActionFrame;",
        "",
        "static const Stage1AActionAsset stage1a_action_assets[STAGE1A_ACTION_SPRITE_COUNT] = {",
    ]
    for sprite in sprites:
        lines.append("  {%d, %d, %d, %d}," % (
            sprite["tile_offset"], sprite["width"], sprite["height"],
            sprite["md_palette_line"]))
    lines += ["};", "", "static const Stage1AActionItem stage1a_action_items[STAGE1A_ACTION_ITEM_COUNT] = {"]
    for item in flat:
        lines.append("  {%d, %d, %d}," % (
            item["sprite_id"], item["x"], item["y"]))
    lines += ["};", "", "static const Stage1AActionFrame stage1a_action_frames[STAGE1A_ACTION_FRAME_COUNT] = {"]
    for first, count in frame_rows:
        lines.append("  {%d, %d}," % (first, count))
    lines += ["};", "", "#endif", ""]
    return "\n".join(lines)


def render_comparison(state, segments, traces, sprites, frames, mappings,
                      palette_lines, palette, output_dir):
    palette = read_word_palette(GFX / "stage1a_room3_pal.bin")
    stream = struct.unpack(
        f">{len((GFX / 'stage1a_room3_stream_map.bin').read_bytes()) // 2}H",
        (GFX / "stage1a_room3_stream_map.bin").read_bytes())
    tiles = (GFX / "stage1a_state_tiles.bin").read_bytes()
    background = render_view(stream, tiles, palette, 53, 30,
                             0, 0, 320, 240).convert("RGBA")
    output_dir.mkdir(parents=True, exist_ok=True)
    sprite_cache = {}
    rows = []
    sheet_rows = (len(frames) + 3) // 4
    sheet = Image.new("RGB", (4 * 512, sheet_rows * 248), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    for index, frame in enumerate(frames):
        trace_index = frame["trace_index"]
        trace = traces[trace_index]
        source_dir = segments[trace_index]["render_dir"]
        source_frame = frame["source_update"]
        pce = Image.open(source_dir / f"frame_{source_frame:04d}.png").convert("RGB")
        md = background.copy()
        source_trace = next(item for item in trace["traces"]
                            if item["source_update"] == source_frame)
        # Reverse order lets earlier PCE SAT entries cover later entries.
        for source in reversed(source_trace["source_sat"]):
            pattern = source["pattern"]
            attr = source["attributes"]
            palette_id = attr & 0x0F
            if palette_id not in SOURCE_PALETTES:
                continue
            key = (pattern, palette_id, attr)
            if key not in sprite_cache:
                sprite_cache[key] = md_rgb_image(
                    decode_sprite(state["VRAM"][2], pattern, attr,
                                  high_byte_first=True),
                    palette_id, mappings, palette_lines, palette)
            md.alpha_composite(sprite_cache[key],
                               (source["screen_x"], source["screen_y"]))

        pce_crop = pce.crop((0, 0, 256, 224))
        md_crop = md.convert("RGB").crop((0, 0, 256, 224))
        a, b = pce_crop.load(), md_crop.load()
        total, exact, absolute_error, maximum_error = 256 * 224, 0, 0, 0
        for y in range(224):
            for x in range(256):
                delta = [abs(a[x, y][c] - b[x, y][c]) for c in range(3)]
                exact += not any(delta)
                absolute_error += sum(delta)
                maximum_error = max(maximum_error, *delta)
        rows.append({
            "sequence": frame["sequence"],
            "source_update": source_frame,
            "pixels": total,
            "exact_pixels": exact,
            "mismatched_pixels": total - exact,
            "mean_absolute_rgb_error_8bit": round(absolute_error / (total * 3), 4),
            "maximum_channel_error_8bit": maximum_error,
        })
        x, y = (index % 4) * 512, (index // 4) * 248
        draw.text((x + 4, y + 2),
                  f"PCE {frame['sequence']} update {source_frame}", fill="white")
        sheet.paste(pce_crop, (x, y + 20))
        sheet.paste(md_crop, (x + 256, y + 20))
    sheet.save(output_dir / "action-frame-comparison.png")
    (output_dir / "action-frame-comparison.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--trace", type=Path, default=DEFAULT_TRACE)
    parser.add_argument("--first-update", type=int, default=1,
                        help="first PCE source update to pack (default: 1)")
    parser.add_argument("--last-update", type=int, default=23,
                        help="last PCE source update to pack (default: 23)")
    parser.add_argument("--render-dir", type=Path,
                        default=ROOT / "build/stg1a-review-20261203/action-frame-audit/pce",
                        help="folder containing source-rendered PCE frame PNGs")
    parser.add_argument("--dash-trace", type=Path,
                        help="optional source trace containing the RUN+DOWN sequence")
    parser.add_argument("--dash-first-update", type=int, default=45)
    parser.add_argument("--dash-last-update", type=int, default=76)
    parser.add_argument("--dash-render-dir", type=Path,
                        help="PCE render folder for --dash-trace")
    parser.add_argument("--hurt-trace", type=Path,
                        help="optional source trace containing Valis's damage animation")
    parser.add_argument("--hurt-first-update", type=int, default=318)
    parser.add_argument("--hurt-last-update", type=int, default=363)
    parser.add_argument("--hurt-source-facing", choices=("left", "right"),
                        default="left",
                        help="direction of the PCE source capture; packed assets are normalized to face right")
    parser.add_argument("--hurt-render-dir", type=Path,
                        help="PCE render folder for --hurt-trace")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build/stg1a-review-20261203/action-frame-audit/md")
    parser.add_argument("--emit-game-assets", action="store_true")
    args = parser.parse_args()
    segments = [{
        "name": "pce_ii",
        "trace": args.trace,
        "first_update": args.first_update,
        "last_update": args.last_update,
        "render_dir": args.render_dir,
    }]
    if args.dash_trace:
        if not args.dash_render_dir:
            parser.error("--dash-render-dir is required with --dash-trace")
        segments.append({
            "name": "run_down",
            "trace": args.dash_trace,
            "first_update": args.dash_first_update,
            "last_update": args.dash_last_update,
            "render_dir": args.dash_render_dir,
        })
    elif args.dash_render_dir:
        parser.error("--dash-render-dir requires --dash-trace")
    if args.hurt_trace:
        if not args.hurt_render_dir:
            parser.error("--hurt-render-dir is required with --hurt-trace")
        segments.append({
            "name": "hurt",
            "trace": args.hurt_trace,
            "first_update": args.hurt_first_update,
            "last_update": args.hurt_last_update,
            "render_dir": args.hurt_render_dir,
            "palettes": (5,),
            "canonicalize_horizontal": args.hurt_source_facing == "left",
            "source_facing": args.hurt_source_facing,
        })
    elif args.hurt_render_dir:
        parser.error("--hurt-render-dir requires --hurt-trace")
    frame_total = 0
    for segment in segments:
        if (segment["first_update"] < 1 or
                segment["last_update"] < segment["first_update"]):
            parser.error(
                f"invalid source-update range for {segment['name']}")
        frame_total += segment["last_update"] - segment["first_update"] + 1
        if not segment["render_dir"].is_dir():
            parser.error(
                f"PCE frame directory does not exist: {segment['render_dir']}")
    if frame_total > 255:
        parser.error("the generated action frame table supports at most 255 frames")
    state = parse(decompress(str(args.state)))
    (packed, sprites, frames, mappings, palette_lines,
     palette_reports, palette) = build_action(state, segments)
    tile_count = len(packed) // 32
    if ACTION_BASE + tile_count > TYPE2_TILE_BASE:
        parser.error(
            f"action tiles overlap Type 2: {ACTION_BASE}+{tile_count} > {TYPE2_TILE_BASE}")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "stage1a_action_sprites.bin").write_bytes(packed)

    atlas_rows = (len(sprites) + 3) // 4
    atlas = Image.new("RGB", (4 * 240, atlas_rows * 190), (28, 31, 38))
    draw = ImageDraw.Draw(atlas)
    for index, sprite in enumerate(sprites):
        x, y = (index % 4) * 240, (index // 4) * 190
        draw.text((x + 4, y + 4),
                  f"PCE {sprite['pattern']} / pal {sprite['pce_palette']}",
                  fill=(235, 235, 235))
        source_image = Image.new("RGBA", (sprite["width"], sprite["height"]),
                                 (0, 0, 0, 0))
        source_pixels = source_image.load()
        cram = source_sprite_cram(state)
        for py, source_row in enumerate(sprite["rows"]):
            for px, index_value in enumerate(source_row):
                if index_value:
                    source_pixels[px, py] = (*vce_word_to_rgb(
                        cram[256 + sprite["pce_palette"] * 16 + index_value]), 255)
        mapped = md_rgb_image(sprite["rows"], sprite["pce_palette"],
                              mappings, palette_lines, palette)
        scale = min(5, 148 // max(sprite["width"], sprite["height"]))
        size = (sprite["width"] * scale, sprite["height"] * scale)
        source_image = source_image.resize(size, Image.Resampling.NEAREST)
        mapped = mapped.resize(size, Image.Resampling.NEAREST)
        atlas.paste(source_image, (x + 4, y + 24), source_image)
        atlas.paste(mapped, (x + 92, y + 24), mapped)
    atlas.save(args.output / "action-sprite-atlas.png")

    traces = [json.loads(segment["trace"].read_text(encoding="utf-8"))
              for segment in segments]
    comparison = render_comparison(state, segments, traces, sprites, frames,
                                   mappings, palette_lines, palette, args.output)
    manifest = {
        "source_state": str(args.state),
        "source_trace": str(args.trace),
        "source_input": "PCE II edge for the first sequence; independent RUN+DOWN edge for the optional second sequence",
        "purpose": "visual state adaptation; enemy overlap and stage-specific damage are unverified",
        "source_render_palette_basis": "The PCE frame probe renders colors from CDRAM $A264.",
        "target_palette_basis": "Saved PCE VCE CRAM; pattern 962 palette 8 uses the stored CDRAM sprite palette as a visual candidate.",
        "palette_caveat": "Sprite palettes 5 and 6 match the saved VCE. VCE palette 8 remains zero through the 30-update static-save room-4 probe, so pattern 962 uses the stored CDRAM palette at $A564 provisionally; its live gameplay CRAM is not verified.",
        "source_sequences": [{
            "name": segment["name"],
            "trace": str(segment["trace"]),
            "source_update_range": [segment["first_update"],
                                    segment["last_update"]],
            "palettes": list(segment.get("palettes", SOURCE_PALETTES)),
            "source_facing": segment.get("source_facing"),
            "canonicalized_horizontal": segment.get(
                "canonicalize_horizontal", False),
        } for segment in segments],
        "target_palette_lines": palette_lines,
        "palette_mapping": palette_reports,
        "tile_base": ACTION_BASE,
        "tile_count": tile_count,
        "sprites": [{key: value for key, value in sprite.items()
                     if key not in ("rows", "target_image")}
                    for sprite in sprites],
        "frames": frames,
        "frame_comparison": comparison,
        "comparison_image": "action-frame-comparison.png",
        "sprite_atlas": "action-sprite-atlas.png",
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if args.emit_game_assets:
        (GFX / "stage1a_action_sprites.bin").write_bytes(packed)
        (ROOT / "game/src/stage1a_action_assets.h").write_text(
            c_header(sprites, frames, tile_count), encoding="utf-8")

    print(json.dumps({
        "sprites": len(sprites),
        "action_frames": len(frames),
        "sequence_frames": {
            segment["name"]: sum(frame["sequence"] == segment["name"]
                                 for frame in frames)
            for segment in segments
        },
        "action_items": sum(len(frame["items"]) for frame in frames),
        "tile_count": tile_count,
        "palette_mapping": palette_reports,
        "comparison_image": str(args.output / "action-frame-comparison.png"),
        "mismatches_by_frame": [row["mismatched_pixels"] for row in comparison],
        "mean_error_by_frame": [row["mean_absolute_rgb_error_8bit"]
                                 for row in comparison],
        "game_assets_written": args.emit_game_assets,
    }, indent=2))


if __name__ == "__main__":
    main()
