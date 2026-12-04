#!/usr/bin/env python3
"""Pack the PCE's frame-stepped STG1A room-2 BAT states for the Mega Drive."""
import json
import struct
from pathlib import Path

from pce_gfx import bg_tile_pixels
from pce_state import decompress, parse
from pce2md import pce_color_to_md


ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "build/stg1a-review-20261203/full-frames/room2"
STATE = ROOT / "states/Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1"
GFX = ROOT / "game/res/gfx"
OUT = GFX
ROOM = 2
MAP_COLUMNS, MAP_ROWS, BAT_ROW = 40, 32, 7
STATE_TILE_COUNT = 644
EVENT_TILE_BASE = 837
SCRIPT_TILE_BASE = EVENT_TILE_BASE
SCRIPT_PALETTE_SWITCH_UPDATE = 608


def md_channels(word):
    return ((word >> 1) & 7, (word >> 5) & 7, (word >> 9) & 7)


def make_palette_slots(words):
    slots = []
    for line in range(3):
        by_word = {}
        for slot in range(16):
            by_word.setdefault(words[line * 16 + slot], slot)
        slots.append(by_word)
    return slots


def assign_tile_palette_lines(tile_colors, line_count):
    unique_sets = sorted({frozenset(colors) for colors in tile_colors.values()},
                         key=lambda colors: (-len(colors), tuple(sorted(colors))))
    bins = [{0} for _ in range(line_count)]
    failed = set()
    nodes = 0

    def visit(index, current):
        nonlocal nodes
        nodes += 1
        if nodes > 500_000:
            return None
        if index == len(unique_sets):
            return current
        signature = tuple(sorted(tuple(sorted(line)) for line in current))
        key = index, signature
        if key in failed:
            return None
        colors = unique_sets[index]
        if any(colors <= line for line in current):
            result = visit(index + 1, current)
            if result is not None:
                return result
            failed.add(key)
            return None
        seen = set()
        for line in sorted(range(line_count),
                           key=lambda i: (len(current[i] | colors), i)):
            if frozenset(current[line]) in seen:
                continue
            seen.add(frozenset(current[line]))
            merged = current[line] | colors
            if len(merged) > 16:
                continue
            updated = [set(values) for values in current]
            updated[line] = merged
            result = visit(index + 1, updated)
            if result is not None:
                return result
        failed.add(key)
        return None

    result = visit(0, bins)
    if result is None:
        raise ValueError(f"script tile colors do not fit {line_count} exact CRAM lines")
    line_for_colors = {colors: line for line, palette in enumerate(result)
                       for colors in unique_sets if colors <= palette}
    assignments = {key: line_for_colors[frozenset(colors)]
                   for key, colors in tile_colors.items()}
    return assignments, result, nodes


def source_tile_colors(pattern, source_palette, source_colors):
    colors = {0}
    for row in bg_tile_pixels(pattern):
        for pixel in row:
            if pixel:
                colors.add(pce_color_to_md(
                    source_colors[source_palette * 16 + pixel]))
    return colors


def pack_script_tile(pattern, source_palette, line, source_colors, color_slots):
    converted = bytearray()
    pixels = bg_tile_pixels(pattern)
    slots = color_slots[line]
    for row in pixels:
        row_words = [0 if pixel == 0 else pce_color_to_md(
            source_colors[source_palette * 16 + pixel]) for pixel in row]
        row_slots = [slots[word] for word in row_words]
        converted.extend((row_slots[x] << 4) | row_slots[x + 1]
                         for x in range(0, 8, 2))
    return bytes(converted)


def pack_source_tile(pattern, source_palette, source_colors, md_palette,
                     palette_slots, tile_lookup, new_tiles):
    pixels = bg_tile_pixels(pattern)
    wanted = {}
    for row in pixels:
        for pixel in row:
            if pixel:
                word = pce_color_to_md(source_colors[source_palette * 16 + pixel])
                wanted[word] = wanted.get(word, 0) + 1

    best = None
    for line in range(3):
        mapping = {0: 0}
        mismatch_pixels = 0
        color_distance = 0
        for word, count in wanted.items():
            exact_slot = palette_slots[line].get(word)
            if exact_slot is not None:
                mapping[word] = exact_slot
                continue
            target = md_channels(word)
            candidates = [
                (sum((a - b) ** 2 for a, b in zip(target, md_channels(md_palette[line * 16 + slot]))),
                 slot)
                for slot in range(16)
            ]
            distance, slot = min(candidates)
            mapping[word] = slot
            mismatch_pixels += count
            color_distance += distance * count

        packed = bytearray()
        for row in pixels:
            words = [0 if value == 0 else pce_color_to_md(
                source_colors[source_palette * 16 + value]) for value in row]
            slots = [mapping[word] for word in words]
            packed.extend((slots[x] << 4) | slots[x + 1]
                          for x in range(0, 8, 2))
        packed = bytes(packed)
        existing = tile_lookup.get(packed)
        candidate = (mismatch_pixels, color_distance, existing is None,
                     line, packed, existing)
        if best is None or candidate[:4] < best[:4]:
            best = candidate

    mismatch_pixels, color_distance, _, line, packed, tile_index = best
    if tile_index is None:
        tile_index = SCRIPT_TILE_BASE + len(new_tiles)
        if tile_index >= 2048:
            raise ValueError("STG1A scripted screen exceeds the Mega Drive tile index")
        new_tiles.append(packed)
        tile_lookup[packed] = tile_index
    return tile_index, line, mismatch_pixels, color_distance


def visible_bat(raw_vram):
    words = []
    for y in range(MAP_ROWS):
        for x in range(MAP_COLUMNS):
            offset = (((BAT_ROW + y) & 63) * 64 + x) * 2
            words.append(int.from_bytes(raw_vram[offset:offset + 2], "little"))
    return words


def state_signature(raw_vram, entries):
    signature = bytearray()
    for word in entries:
        signature.extend(word.to_bytes(2, "little"))
    tile_ids = sorted({word & 0x0FFF for word in entries})
    for tile_id in tile_ids:
        signature.extend(tile_id.to_bytes(2, "little"))
        offset = tile_id * 32
        signature.extend(raw_vram[offset:offset + 32])
    return bytes(signature)


def main():
    state = parse(decompress(str(STATE)))
    cdram = state["CDRAM"][2]
    source_colors = struct.unpack("<256H", cdram[0xA264:0xA264 + 512])
    palette_resource = (GFX / f"stage1a_room{ROOM}_pal.bin").read_bytes()
    md_palette = struct.unpack(">64H", palette_resource[2:])
    palette_slots = make_palette_slots(md_palette)

    base_tiles = (GFX / "stage1a_state_tiles.bin").read_bytes()
    if len(base_tiles) != STATE_TILE_COUNT * 32:
        raise ValueError("stage1a base atlas count changed")
    tile_lookup = {}
    for index in range(STATE_TILE_COUNT):
        tile_lookup.setdefault(base_tiles[index * 32:(index + 1) * 32], index)
    new_tiles = []
    conversion_cache = {}

    trace_doc = json.loads((CAPTURE / "trace.json").read_text())
    source_states = []
    previous_signature = None
    for row in trace_doc["traces"]:
        update = row["source_update"]
        if update == 0:
            continue
        raw_vram = (CAPTURE / "raw-vram" / f"frame_{update:04d}.vram").read_bytes()
        entries = visible_bat(raw_vram)
        signature = state_signature(raw_vram, entries)
        if signature == previous_signature:
            continue
        previous_signature = signature
        source_states.append({"update": update, "raw_vram": raw_vram,
                              "entries": entries})

    switch_index = next((index for index, item in enumerate(source_states)
                         if item["update"] >= SCRIPT_PALETTE_SWITCH_UPDATE),
                        len(source_states))
    if switch_index == len(source_states):
        raise ValueError("the captured script never reaches the four-line palette phase")
    post_tile_colors = {}
    for item in source_states[switch_index:]:
        raw_vram = item["raw_vram"]
        for word in item["entries"]:
            tile_id, source_palette = word & 0x0FFF, word >> 12
            pattern = raw_vram[tile_id * 32:tile_id * 32 + 32]
            key = (pattern, source_palette)
            post_tile_colors.setdefault(key, source_tile_colors(
                pattern, source_palette, source_colors))
    post_tile_lines, script_line_colors, palette_search_nodes = (
        assign_tile_palette_lines(post_tile_colors, 3))
    script_palette_slots = []
    script_md_palette = [0] * 64
    for line, colors in enumerate(script_line_colors):
        slots = {0: 0}
        for slot, color in enumerate(sorted(colors - {0}), 1):
            slots[color] = slot
            script_md_palette[line * 16 + slot] = color
        script_palette_slots.append(slots)

    updates = [item["update"] for item in source_states]
    maps = bytearray()
    state_meta = []
    total_quantized = 0
    max_tile_distance = 0
    for state_index, item in enumerate(source_states):
        raw_vram, entries = item["raw_vram"], item["entries"]
        update_errors = 0
        update_distance = 0
        for word in entries:
            tile_id, source_palette = word & 0x0FFF, word >> 12
            pattern = raw_vram[tile_id * 32:tile_id * 32 + 32]
            tile_key = (pattern, source_palette)
            if state_index < switch_index:
                converted = conversion_cache.get(tile_key)
                if converted is None:
                    converted = pack_source_tile(
                        pattern, source_palette, source_colors, md_palette,
                        palette_slots, tile_lookup, new_tiles)
                    conversion_cache[tile_key] = converted
                tile_index, line, mismatch_pixels, color_distance = converted
            else:
                line = post_tile_lines[tile_key]
                packed = pack_script_tile(pattern, source_palette, line,
                                          source_colors, script_palette_slots)
                tile_index = tile_lookup.get(packed)
                if tile_index is None:
                    tile_index = SCRIPT_TILE_BASE + len(new_tiles)
                    if tile_index >= 2048:
                        raise ValueError("script atlas exceeds the Mega Drive tile index")
                    new_tiles.append(packed)
                    tile_lookup[packed] = tile_index
                mismatch_pixels, color_distance = 0, 0
            update_errors += mismatch_pixels
            update_distance += color_distance
            packed_entry = tile_index | (line << 13)
            maps.extend(packed_entry.to_bytes(2, "big"))
        total_quantized += update_errors
        max_tile_distance = max(max_tile_distance, update_distance)
        state_meta.append({
            "map_index": state_index,
            "first_source_update": item["update"],
            "quantized_pixels_in_40x32_capture": update_errors,
            "palette_color_distance": update_distance,
            "palette": ("room2" if state_index < switch_index else
                        "script-3-background-lines-plus-actor-line"),
        })

    if not source_states:
        raise ValueError("no scripted BAT states were found")
    tile_data = b"".join(new_tiles)
    (OUT / "stage1a_room2_script_maps.bin").write_bytes(maps)
    (OUT / "stage1a_room2_script_tiles.bin").write_bytes(tile_data)
    script_palette_raw = bytes((0, 63)) + struct.pack(">64H", *script_md_palette)
    (OUT / "stage1a_room2_script_pal.bin").write_bytes(script_palette_raw)
    metadata = {
        "source_trace": str(CAPTURE / "trace.json"),
        "source_state": str(STATE),
        "source_vdc_scroll": [0, 56],
        "map_dimensions_cells": [MAP_COLUMNS, MAP_ROWS],
        "map_encoding": "row-major, big-endian Mega Drive plane entries",
        "first_source_updates": updates,
        "map_count": len(updates),
        "map_bytes": len(maps),
        "new_tile_base": SCRIPT_TILE_BASE,
        "new_tile_count": len(new_tiles),
        "new_tile_bytes": len(tile_data),
        "max_tile_index": (SCRIPT_TILE_BASE + len(new_tiles) - 1
                            if new_tiles else STATE_TILE_COUNT - 1),
        "quantized_pixels_total_over_unique_maps": total_quantized,
        "source_palette": "CDRAM+$A264; room2 palette through update 512, then three background CRAM lines from update 608 with line 3 reserved for actors",
        "palette_switch_update": SCRIPT_PALETTE_SWITCH_UPDATE,
        "palette_switch_map_index": switch_index,
        "script_palette_search_nodes": palette_search_nodes,
        "script_palette_lines": [len(colors) for colors in script_line_colors],
        "states": state_meta,
        "scope": "BG BAT/VRAM only; post-flip backgrounds use CRAM lines 0-2 and line 3 remains available for source actors and events",
    }
    (OUT / "stage1a_room2_script.json").write_text(
        json.dumps(metadata, indent=2) + "\n")
    header = (
        "#ifndef VALIS3_STAGE1A_ROOM2_SCRIPT_ASSETS_H\n"
        "#define VALIS3_STAGE1A_ROOM2_SCRIPT_ASSETS_H\n"
        f"#define STAGE1A_ROOM2_SCRIPT_MAP_COUNT {len(updates)}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_MAP_BYTES {MAP_COLUMNS * MAP_ROWS * 2}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_TILE_BASE {SCRIPT_TILE_BASE}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_TILE_COUNT {len(new_tiles)}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_DURATION {trace_doc['completed_updates']}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_PALETTE_SWITCH_MAP {switch_index}\n"
        f"#define STAGE1A_ROOM2_SCRIPT_PALETTE_SWITCH_UPDATE {SCRIPT_PALETTE_SWITCH_UPDATE}\n"
        "static const u16 stage1a_room2_script_updates[STAGE1A_ROOM2_SCRIPT_MAP_COUNT] = {\n  "
        + ", ".join(str(update) for update in updates)
        + "\n};\n#endif\n"
    )
    (ROOT / "game/src/stage1a_room2_script_assets.h").write_text(header)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
