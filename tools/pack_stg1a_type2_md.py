#!/usr/bin/env python3
"""Extract and remap the STG1A Type 2 enemy for the Mega Drive VDP."""
import argparse
from collections import Counter
from itertools import combinations
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from extract_stg1a_event_objects import (  # noqa: E402
    RECORD_BASE, RECORD_SIZE, STATE, animation_sequence, decode_frame,
)
from pce2md import pce_color_to_md  # noqa: E402
from pce_state import decompress, parse  # noqa: E402
from pack_stage_state import pack_sprite  # noqa: E402
from pack_stg1a_event_objects_md import (  # noqa: E402
    color_map, md_rgb,
)
from pack_state_window import used_colors_by_line  # noqa: E402
from render_pce_state import word  # noqa: E402

GFX = ROOT / "game/res/gfx"
HEADER = ROOT / "game/src/stage1a_type2_assets.h"
ASSET = GFX / "stage1a_type2_sprites.bin"
PALETTE_PATH = GFX / "stage1a_room3_pal.bin"
ENEMY_PALETTE = GFX / "stage1a_room3_type2_pal.bin"
TYPE_ID = 2
PALETTE_TABLE = 0xA464
ANIMATIONS = (36, 37)
TILE_BASE = 1280
FRAME_TILE_COUNTS = {75: 12, 76: 12, 77: 12, 78: 12, 79: 16}
DEFAULT_TRACE = ROOT / "build/stg1a-review-20261203/actor-pool/type2-natural-encounter-1300.json"


def md_rgb8(word_value):
    return tuple(component * 255 // 7 for component in md_rgb(word_value))


def compare_pixels(source_image, indexed, mapping, mapping_lines,
                   target_palette):
    target = Image.new("RGBA", source_image.size, (0, 0, 0, 0))
    source_pixels, target_pixels = source_image.load(), target.load()
    opaque = exact = absolute_error = 0
    for y, row in enumerate(indexed):
        for x, index in enumerate(row):
            if not index:
                continue
            line = mapping_lines[index]
            color = md_rgb8(target_palette[line * 16 + mapping[index]])
            target_pixels[x, y] = (*color, 255)
            opaque += 1
            exact += source_pixels[x, y][:3] == color
            absolute_error += sum(abs(a - b) for a, b in
                                  zip(source_pixels[x, y][:3], color))
    return target, {
        "opaque_pixels": opaque,
        "exact_rgb_pixels": exact,
        "exact_rgb_percent": round(100 * exact / opaque, 2) if opaque else 100,
        "mean_absolute_rgb_error_8bit": round(
            absolute_error / (opaque * 3), 3) if opaque else 0,
    }


def room3_background_slots():
    """Include static maps, the HUD and every streamed area-4 map cell."""
    tiles = bytearray(2048 * 32)
    state_tiles = (GFX / "stage1a_state_tiles.bin").read_bytes()
    tiles[:len(state_tiles)] = state_tiles
    screens = []
    for name in (
        "stage1a_room3_map.bin",
        "stage1a_room3_hud.bin",
        "stage1a_room3_stream_map.bin",
    ):
        data = (GFX / name).read_bytes()
        if len(data) % 2:
            raise ValueError(f"malformed room-3 map: {name}")
        screens.append([
            (entry & 0x07FF, (entry >> 13) & 3)
            for (entry,) in struct.iter_unpack(">H", data)
        ])
    return used_colors_by_line(screens, tiles)


def room3_sprite_slots():
    """Reserve all line-3 colors used by Valis, actions and pickups."""
    names = ("stage1a_state_actors.bin", "stage1a_action_sprites.bin",
             "city_items.bin")
    return {
        index
        for name in names
        for byte in (GFX / name).read_bytes()
        for index in (byte >> 4, byte & 15)
        if index
    }


def source_frame_weights(trace_path, cdram, vram, pce_palette):
    """Weight decoded colors by the Type 2 frames in a full PCE source route."""
    frame_weights = Counter()
    if trace_path and trace_path.is_file():
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        for source_frame in trace.get("frames", []):
            for actor in source_frame.get("active_actors", []):
                if (actor.get("type") == TYPE_ID and
                        actor.get("frame") in FRAME_TILE_COUNTS):
                    frame_weights[actor["frame"]] += 1
        weight_source = str(trace_path) if frame_weights else None
    else:
        weight_source = None
    if not frame_weights:
        # Duration $FF means hold until source AI changes animation. The
        # traced swoop holds frame 79 for 29 source updates.
        for animation_id in ANIMATIONS:
            _pointer, sequence = animation_sequence(cdram, animation_id)
            for frame_id, duration in sequence:
                frame_weights[frame_id] += min(duration, 30)
        weight_source = "PCE animation-table durations (255 capped at 30)"

    frequencies = Counter()
    for frame_id, duration in frame_weights.items():
        _image, indexed, _descriptor, _parts, _origin = decode_frame(
            cdram, vram, frame_id, pce_palette)
        for row in indexed:
            for index in row:
                if index:
                    frequencies[index] += duration
    return frame_weights, frequencies, weight_source


def best_palette_mapping(source_palette, palette, frequencies,
                         background_slots, sprite_slots):
    """Maximize exact source pixels while changing only unused CRAM slots."""
    free_slots = [
        (line, slot)
        for line in range(4)
        for slot in range(1, 16)
        if slot not in background_slots[line] and
        not (line == 3 and slot in sprite_slots)
    ]
    # Do not consume a spare CRAM entry for a color already present on any
    # palette line. In this room the only unused entry is often black ($000).
    existing_colors = set(palette)
    source_colors = sorted({source_palette[index]
                            for index in frequencies if index} - existing_colors)
    best = None
    max_replace = min(len(free_slots), len(source_colors))
    candidates = [chosen
                 for replace_count in range(max_replace + 1)
                 for chosen in combinations(source_colors, replace_count)]
    for chosen in candidates:
        target_palette = palette[:]
        assigned = {}
        for (line, slot), color in zip(free_slots, chosen):
            target_palette[line * 16 + slot] = color
            assigned[(line, slot)] = color
        mapping = [0] * 16
        mapping_lines = [3] * 16
        exact_pixels = squared_error = 0
        for index in range(1, 16):
            line, slot = min(
                ((line, slot) for line in range(4)
                 for slot in range(1, 16)),
                key=lambda pair: (
                    sum((a - b) ** 2 for a, b in zip(
                        md_rgb(source_palette[index]),
                        md_rgb(target_palette[pair[0] * 16 + pair[1]]))),
                    pair[0], pair[1]))
            mapping[index], mapping_lines[index] = slot, line
            color = target_palette[line * 16 + slot]
            error = sum((a - b) ** 2 for a, b in zip(
                md_rgb(source_palette[index]), md_rgb(color)))
            squared_error += error * frequencies[index]
            if color == source_palette[index]:
                exact_pixels += frequencies[index]
        key = (-exact_pixels, squared_error, tuple(chosen))
        if best is None or key < best[0]:
            best = (key, target_palette, mapping, mapping_lines, assigned,
                    squared_error, exact_pixels)
    return {
        "palette": best[1],
        "mapping": best[2],
        "mapping_lines": best[3],
        "assigned": best[4],
        "squared_error": best[5],
        "exact_pixels": best[6],
        "free_slots": free_slots,
    }


def encounter_trace_rows(trace_path, camera_y_q4):
    """Return active and inactive Type 2 states as room-local Q4 rows."""
    if not trace_path or not trace_path.is_file():
        return None, [], None, None, 0
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    frames_by_update = {frame["source_update"]: frame
                        for frame in trace.get("frames", [])}
    by_update = {}
    for source_frame in trace.get("frames", []):
        for actor in source_frame.get("active_actors", []):
            if actor.get("type") == TYPE_ID:
                by_update[source_frame["source_update"]] = (
                    source_frame, actor)
                break
    if not by_update:
        return None, [], None, None, 0
    first_update, last_update = min(by_update), max(by_update)
    frame_indices = {frame_id: index
                     for index, frame_id in enumerate(
                         sorted(FRAME_TILE_COUNTS))}
    rows = []
    for update in range(first_update, last_update + 1):
        source_frame = frames_by_update.get(update)
        if source_frame is None:
            raise ValueError(f"missing PCE source update {update}")
        camera = source_frame.get("camera_position_12_4_raw")
        if not camera or camera[1] != camera_y_q4:
            raise ValueError("Type 2 trace camera changed; split the motion path")
        row = {
            "source_update": update,
            "x_q4": 0,
            "y_q4": 0,
            "frame_index": 0,
            "pce_frame": None,
            "contact_active": 0,
            "active": 0,
            "hp": 0,
        }
        pair = by_update.get(update)
        if pair:
            _source_frame, actor = pair
            pce_frame = actor["frame"]
            if pce_frame not in frame_indices:
                raise ValueError(f"unpacked Type 2 frame {pce_frame}")
            row.update({
                "x_q4": actor["x_12_4_raw"],
                "y_q4": actor["y_12_4_raw"] - camera_y_q4,
                "frame_index": frame_indices[pce_frame],
                "pce_frame": pce_frame,
                "contact_active": int(bool(actor["class_flags"] & 0x80)),
                "active": 1,
                "hp": actor["hp"],
            })
        rows.append(row)

    signatures = [tuple(row[key] for key in
                        ("x_q4", "y_q4", "frame_index", "contact_active",
                         "active", "hp")) for row in rows]
    loop_start = loop_period = None
    # Only select a cycle when two full source segments match exactly.
    for period in range(120, min(300, len(rows) // 2) + 1):
        for start in range(0, len(rows) - period * 2 + 1):
            if signatures[start:start + period] == \
                    signatures[start + period:start + period * 2]:
                loop_start, loop_period = start, period
                break
        if loop_start is not None:
            break
    observed_rows = len(rows)
    if loop_start is not None:
        rows = rows[:loop_start + loop_period]
    return first_update, rows, loop_start, loop_period, observed_rows


def header_text(frame_rows, layer_rows, tile_count, mapping, mapping_lines,
                trace_start_update, trace_rows, loop_start_index):
    rows = [
        "#ifndef VALIS3_STAGE1A_TYPE2_ASSETS_H",
        "#define VALIS3_STAGE1A_TYPE2_ASSETS_H",
        "",
        "/* Generated by tools/pack_stg1a_type2_md.py from PCE STG1A data. */",
        f"#define STAGE1A_TYPE2_TILE_BASE {TILE_BASE}",
        f"#define STAGE1A_TYPE2_TILE_COUNT {tile_count}",
        f"#define STAGE1A_TYPE2_FRAME_COUNT {len(frame_rows)}",
        f"#define STAGE1A_TYPE2_LAYER_COUNT {len(layer_rows)}",
        f"#define STAGE1A_TYPE2_TRACE_COUNT {len(trace_rows)}",
        f"#define STAGE1A_TYPE2_TRACE_FIRST_UPDATE {trace_start_update or 0}",
        f"#define STAGE1A_TYPE2_TRACE_LOOP_INDEX {loop_start_index or 0}",
        "",
        "typedef struct {",
        "  u16 tile_offset;",
        "  u8 palette;",
        "} Stage1AType2Layer;",
        "",
        "typedef struct {",
        "  u8 pce_frame, first_layer, layer_count, width, height;",
        "  s16 origin_x, origin_y;",
        "} Stage1AType2Frame;",
        "",
        "typedef struct {",
        "  u16 x_q4;",
        "  s16 y_q4;",
        "  u8 frame_index, contact_active, active, hp;",
        "} Stage1AType2Trace;",
        "",
        "static const Stage1AType2Trace stage1a_type2_trace[STAGE1A_TYPE2_TRACE_COUNT] = {",
    ]
    rows.extend("  {%d, %d, %d, %d, %d, %d}, /* source update %d */" % (
        step["x_q4"], step["y_q4"], step["frame_index"],
        step["contact_active"], step["active"], step["hp"],
        step["source_update"])
        for step in trace_rows)
    rows += [
        "};",
        "",
        "static const Stage1AType2Layer stage1a_type2_layers[STAGE1A_TYPE2_LAYER_COUNT] = {",
    ]
    rows.extend("  {%d, %d}," % (layer["tile_offset"], layer["palette_line"])
                for layer in layer_rows)
    rows += [
        "};",
        "",
        "static const Stage1AType2Frame stage1a_type2_frames[STAGE1A_TYPE2_FRAME_COUNT] = {",
    ]
    rows.extend("  {%d, %d, %d, %d, %d, %d, %d}," % (
        frame["pce_frame"], frame["first_layer"], frame["layer_count"],
        frame["dimensions"][0], frame["dimensions"][1],
        frame["origin"][0], frame["origin"][1]) for frame in frame_rows)
    rows += [
        "};",
        "",
        "/* PCE animation 36: 75/76/77/76 for 8/11/8/11 source updates. */",
        "static const u8 stage1a_type2_patrol_frames[4] = {0, 1, 2, 1};",
        "static const u8 stage1a_type2_patrol_durations[4] = {8, 11, 8, 11};",
        "/* PCE animation 37: 76/78/76/79 for 5/5/3/255 source updates. */",
        "static const u8 stage1a_type2_dive_frames[4] = {1, 3, 1, 4};",
        "static const u8 stage1a_type2_dive_durations[4] = {5, 5, 3, 255};",
        "",
        "/* PCE color index -> Mega Drive CRAM slot and palette line. */",
        "static const u8 stage1a_type2_color_map[16] = {",
        "  " + ", ".join(str(value) for value in mapping),
        "};",
        "static const u8 stage1a_type2_color_line[16] = {",
        "  " + ", ".join(str(value) for value in mapping_lines),
        "};",
        "",
        "#endif",
        "",
    ]
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", type=Path, default=STATE)
    ap.add_argument("--trace", type=Path, default=DEFAULT_TRACE,
                    help="full source-frame route used to weight sprite colors")
    ap.add_argument("--output", type=Path,
                    default=ROOT / "build/stg1a-review-20261203/type2-assets")
    ap.add_argument("--emit-game-assets", action="store_true",
                    help="write the sprite binary, room palette and C header")
    args = ap.parse_args()
    state = parse(decompress(str(args.state)))
    cdram, vram = state["CDRAM"][2], state["VRAM"][2]
    if cdram[0xA000:0xA005] != b"STG1A":
        raise ValueError("expected a resident STG1A source state")
    record = cdram[RECORD_BASE + TYPE_ID * RECORD_SIZE:
                   RECORD_BASE + (TYPE_ID + 1) * RECORD_SIZE]
    if len(record) != RECORD_SIZE:
        raise ValueError("Type 2 source object record is truncated")
    pce_palette = record[3]
    if pce_palette != 0:
        raise ValueError(f"expected PCE palette 0, got {pce_palette}")

    animation_data = {}
    for animation_id in ANIMATIONS:
        pointer, sequence = animation_sequence(cdram, animation_id)
        animation_data[animation_id] = {"pointer": pointer, "sequence": sequence}
    frame_weights, frequencies, weight_source = source_frame_weights(
        args.trace, cdram, vram, pce_palette)

    palette_data = PALETTE_PATH.read_bytes()
    if len(palette_data) != 130:
        raise ValueError("room-3 palette must contain its header and 64 colors")
    original_palette = list(struct.unpack_from(">64H", palette_data, 2))
    target_palette = original_palette[:]
    source_palette = [pce_color_to_md(word(
        cdram, PALETTE_TABLE + (pce_palette * 16 + index) * 2))
        for index in range(16)]
    source_vce_palette0 = list(struct.unpack_from(
        "<16H", state["color_table"][2], 256 * 2))
    weights = [0] + [frequencies[index] for index in range(1, 16)]
    error_before, negative_exact_before, _baseline_line, _baseline_mapping = color_map(
        source_palette, target_palette, weights)
    background_slots = room3_background_slots()
    sprite_slots = room3_sprite_slots()
    optimized = best_palette_mapping(
        source_palette, target_palette, frequencies,
        background_slots, sprite_slots)
    mapping = optimized["mapping"]
    mapping_lines = optimized["mapping_lines"]
    target_palette = optimized["palette"]
    weighted_error = optimized["squared_error"]
    weighted_exact = optimized["exact_pixels"]
    reassigned_slots = [
        {"line": line, "slot": slot,
         "before": f"${original_palette[line * 16 + slot]:03X}",
         "after": f"${color:03X}"}
        for (line, slot), color in optimized["assigned"].items()
    ]
    (trace_start_update, trace_rows, loop_start_index, loop_period,
     observed_trace_rows) = encounter_trace_rows(args.trace, 8192)
    if args.emit_game_assets and not trace_rows:
        raise ValueError("--emit-game-assets requires a complete Type 2 encounter trace")

    args.output.mkdir(parents=True, exist_ok=True)
    frame_rows = []
    layer_rows = []
    packed = bytearray()
    atlas = Image.new("RGB", (5 * 160, 128), (28, 31, 38))
    draw = ImageDraw.Draw(atlas)
    for frame_index, frame_id in enumerate(sorted(FRAME_TILE_COUNTS)):
        source, indexed, descriptor, parts, origin = decode_frame(
            cdram, vram, frame_id, pce_palette)
        expected_tiles = (source.width // 8) * (source.height // 8)
        if expected_tiles != FRAME_TILE_COUNTS[frame_id]:
            raise ValueError(f"PCE frame {frame_id} has an unexpected tile count")
        target, quality = compare_pixels(
            source, indexed, mapping, mapping_lines, target_palette)
        active_lines = sorted({mapping_lines[value]
                               for row in indexed for value in row if value})
        first_layer = len(layer_rows)
        for line in active_lines:
            layer_indices = [
                [mapping[value] if value and mapping_lines[value] == line else 0
                 for value in row]
                for row in indexed
            ]
            payload = pack_sprite(layer_indices)
            if len(payload) != expected_tiles * 32:
                raise ValueError(f"PCE frame {frame_id} has malformed layer tiles")
            layer_rows.append({
                "frame": frame_id,
                "tile_offset": len(packed) // 32,
                "tile_count": expected_tiles,
                "palette_line": line,
            })
            packed.extend(payload)
        frame_rows.append({
            "pce_frame": frame_id,
            "first_layer": first_layer,
            "layer_count": len(layer_rows) - first_layer,
            "descriptor": f"${descriptor:04X}",
            "dimensions": [source.width, source.height],
            "origin": origin,
            "parts": parts,
            "comparison": quality,
        })
        source_path = args.output / f"pce_frame_{frame_id:02d}.png"
        target_path = args.output / f"md_frame_{frame_id:02d}.png"
        source.save(source_path)
        target.save(target_path)
        for column, image in enumerate((source, target)):
            scaled = image.resize((image.width * 3, image.height * 3),
                                  Image.Resampling.NEAREST)
            atlas.paste(scaled, (frame_index * 160 + 4 + column * 80, 24), scaled)
        draw.text((frame_index * 160 + 4, 4), f"PCE {frame_id:02d} / MD",
                  fill=(240, 240, 240))
    atlas.save(args.output / "atlas.png")

    tile_count = len(packed) // 32
    report = {
        "source_state": str(args.state),
        "source_object": {
            "type": TYPE_ID,
            "record_offset": f"${RECORD_BASE + TYPE_ID * RECORD_SIZE:04X}",
            "record_hex": record.hex(),
            "class_id": record[0],
            "initial_state": record[1],
            "initial_animation": record[2],
            "pce_palette": pce_palette,
            "pce_cdram_palette_words": [
                f"${word(cdram, PALETTE_TABLE + index * 2):03X}"
                for index in range(16)],
            "supplied_save_live_vce_palette0_words": [
                f"${value:03X}" for value in source_vce_palette0],
            "supplied_save_live_vce_palette0_nonzero_colors": sum(
                value != 0 for value in source_vce_palette0),
            "animations": {
                str(key): {
                    "pointer": f"${value['pointer']:04X}",
                    "frame_duration_source_updates": [
                        {"frame": frame, "duration": duration}
                        for frame, duration in value["sequence"]],
                } for key, value in animation_data.items()
            },
        },
        "motion_trace": {
            "source": str(args.trace) if trace_rows else None,
            "route_scope": (
                "synthetic RIGHT/LEFT/neutral input through original PCE source updates; "
                "flight starts at the first active Type 2 update"),
            "first_source_update": trace_start_update,
            "observed_source_updates": observed_trace_rows,
            "source_updates": len(trace_rows),
            "loop_start_source_update": (
                trace_start_update + loop_start_index
                if loop_start_index is not None else None),
            "loop_start_index": loop_start_index,
            "loop_period_source_updates": loop_period,
            "loop_repetitions_verified": 2 if loop_period else 0,
            "camera_y_q4": 8192 if trace_rows else None,
            "room_local_y_conversion": "PCE actor Y minus PCE camera Y",
            "key_frames": [step for step in trace_rows
                           if step["source_update"] in
                           (141, 278, 279, 288, 293, 301, 317, 330, 339,
                            400, 717, 718, 928)],
        },
        "target": {
            "screen_resolution": "320x240",
            "palette_lines_used": sorted(set(mapping_lines[1:])),
            "palette_lines": 4,
            "colors_on_screen_limit": 64,
            "background_and_room3_sprites_preserved": True,
            "source_index_to_md_slot": mapping,
            "source_index_to_md_line": mapping_lines,
            "single_line_weighted_squared_error_3bit": error_before,
            "layered_weighted_squared_error_3bit": weighted_error,
            "source_frame_weights": dict(frame_weights),
            "weight_source": weight_source,
            "duration_weighted_exact_source_pixels": weighted_exact,
            "duration_weighted_source_pixels": sum(weights),
            "reassigned_unused_palette_slots": reassigned_slots,
            "background_used_slots_by_line": [sorted(slots)
                                               for slots in background_slots],
            "room3_sprite_used_slots_on_line3": sorted(sprite_slots),
            "available_slots_before_allocation": optimized["free_slots"],
        },
        "tile_resource": {
            "base": TILE_BASE,
            "tile_count": tile_count,
            "bytes": len(packed),
            "capacity_end_tile": TILE_BASE + tile_count,
            "layers": layer_rows,
            "frames": frame_rows,
        },
        "atlas": "atlas.png",
        "limitations": [
            "Each Mega Drive sprite layer uses one of the four existing CRAM lines; transparent overlays combine them without increasing the 64-color limit.",
            "Only palette slots unused by every room-3 map, HUD, Valis pose, action pose and pickup are reassigned.",
            "The supplied Mednafen state leaves PCE VCE palette 0 at zero; displayed source colors therefore use the stored CDRAM sprite table and remain a visual candidate.",
            "Animation frames, spawn, flight positions and contact-active flags follow a synthetic-input PCE source trace. A 211-update loop was observed twice; the source trace is not a Mednafen gameplay movie.",
        ],
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.emit_game_assets:
        ASSET.write_bytes(packed)
        ENEMY_PALETTE.write_bytes(
            palette_data[:2] + struct.pack(">64H", *target_palette))
        HEADER.write_text(header_text(
            frame_rows, layer_rows, tile_count, mapping, mapping_lines,
            trace_start_update, trace_rows, loop_start_index or 0),
            encoding="utf-8")
    print(json.dumps({
        "animation_sequences": report["source_object"]["animations"],
        "palette_lines_used": report["target"]["palette_lines_used"],
        "weighted_exact_percent": round(
            100 * weighted_exact / sum(weights), 2) if sum(weights) else 100,
        "weight_source": weight_source,
        "source_frame_weights": dict(frame_weights),
        "reassigned_unused_palette_slots": reassigned_slots,
        "motion_trace": {
            "first_source_update": trace_start_update,
            "observed_source_updates": observed_trace_rows,
            "source_updates": len(trace_rows),
            "loop_start_index": loop_start_index,
            "loop_period_source_updates": loop_period,
            "key_frames": report["motion_trace"]["key_frames"],
        },
        "frames": [{"id": frame["pce_frame"],
                    "size": frame["dimensions"],
                    "origin": frame["origin"],
                    "layer_count": frame["layer_count"],
                    "comparison": frame["comparison"]}
                   for frame in frame_rows],
        "tile_count": tile_count,
        "output": str(args.output),
        "game_assets_emitted": args.emit_game_assets,
    }, indent=2))


if __name__ == "__main__":
    main()
