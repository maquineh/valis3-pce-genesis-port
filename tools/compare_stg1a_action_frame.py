#!/usr/bin/env python3
"""Compare PCE input-state frames with the current STG1A MD actor art."""
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

from compare_stg1a_stream_map import render_view

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "game/res/gfx"
CAPTURES = ROOT / "build/stg1a-review-20261203/action-input"
OUTER_LOOP = ROOT / "build/stg1a-review-20261203/outer-loop"


def md_rgb(word):
    return tuple(((word >> shift) & 7) * 255 // 7 for shift in (1, 5, 9))


def actor_pixels(frame, palette):
    image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
    pixels = image.load()
    starts = ((0, 0, 0, 32, 32), (16, 32, 0, 32, 32),
              (32, 0, 32, 32, 16), (40, 32, 32, 32, 16))
    for tile_start, left, top, width, height in starts:
        for local_x in range(width):
            for local_y in range(height):
                tile_x, px = divmod(local_x, 8)
                tile_y, py = divmod(local_y, 8)
                tile = tile_start + tile_x * (height // 8) + tile_y
                packed = frame[tile * 32 + py * 4 + px // 2]
                color = packed >> 4 if px % 2 == 0 else packed & 15
                if color:
                    pixels[left + local_x, top + local_y] = (
                        *md_rgb(palette[48 + color]), 255)
    return image


def main():
    room = 3
    map_data = struct.unpack(
        f">{len((GFX / 'stage1a_room3_stream_map.bin').read_bytes()) // 2}H",
        (GFX / "stage1a_room3_stream_map.bin").read_bytes())
    tiles = (GFX / "stage1a_state_tiles.bin").read_bytes()
    palette_data = (GFX / "stage1a_room3_pal.bin").read_bytes()
    if len(palette_data) != 130 or palette_data[:2] != bytes((0, 63)):
        raise ValueError("malformed room 3 palette")
    palette = struct.unpack(">64H", palette_data[2:])
    actors = (GFX / "stage1a_state_actors.bin").read_bytes()

    md_scene = render_view(map_data, tiles, palette, 53, 30,
                           0, 0, 320, 240).convert("RGBA")
    md_scene.alpha_composite(actor_pixels(actors[:48 * 32], palette),
                             (24, 176))
    pce_neutral = Image.open(
        OUTER_LOOP / "pce-room3-neutral/frame_0001.png").convert("RGB")
    pce_action = Image.open(
        OUTER_LOOP / "pce-room3-bit02/frame_0001.png").convert("RGB")

    panel = Image.new("RGB", (864, 270), (18, 18, 22))
    draw = ImageDraw.Draw(panel)
    draw.text((4, 5), "PCE $22=00 / update 1", fill="white")
    draw.text((264, 5), "PCE $22=02 / update 1", fill="white")
    draw.text((524, 5), "Mega Drive 320x240 / current pose", fill="white")
    panel.paste(pce_neutral, (0, 24))
    panel.paste(pce_action, (260, 24))
    panel.paste(md_scene.convert("RGB"), (520, 24))
    draw.text((4, 254),
              "PCE: synthetic frame from static state. MD: asset/map render, not emulator capture.",
              fill=(210, 210, 210))

    output = CAPTURES / "pce-action-vs-megadrive-current.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    panel.save(output)

    montage = Image.new("RGB", (4 * 400, 3 * 184), (18, 18, 22))
    montage_draw = ImageDraw.Draw(montage)
    for update in range(1, 13):
        left = ((update - 1) % 4) * 400
        top = ((update - 1) // 4) * 184
        montage_draw.text((left + 4, top + 2), f"PCE source update {update}",
                          fill="white")
        for column, directory in enumerate(("pce-room3-neutral",
                                            "pce-room3-bit02")):
            frame = Image.open(
                OUTER_LOOP / directory / f"frame_{update:04d}.png").convert("RGB")
            frame = frame.crop((0, 144, 96, 224)).resize(
                (192, 160), Image.Resampling.NEAREST)
            montage.paste(frame, (left + column * 196, top + 22))
    montage_path = CAPTURES / "pce-action-first-12-updates.png"
    montage.save(montage_path)

    neutral_trace = json.loads(
        (OUTER_LOOP / "room3-neutral-30.json").read_text(encoding="utf-8"))
    action_trace = json.loads(
        (OUTER_LOOP / "room3-bit02-30.json").read_text(encoding="utf-8"))
    routine_trace = json.loads(
        (CAPTURES / "room3-i-button.json").read_text(encoding="utf-8"))
    first_action_update = next(
        trace for trace in action_trace["traces"]
        if trace["source_update"] == 1)
    first_neutral_update = next(
        trace for trace in neutral_trace["traces"]
        if trace["source_update"] == 1)
    action_visible_updates = [
        trace["source_update"] for trace in action_trace["traces"]
        if trace["source_update"] and trace["source_sat_entries"]
    ]
    action_branch = next(
        entry for entry in routine_trace["first_update_routine_trace"]
        if "$243C" in entry["changed_player_state"])
    report = {
        "source_update": 1,
        "source_input": {"hit_buffer_22": 2, "hold_buffer_23": 0},
        "physical_button_mapping_verified": False,
        "source_neutral_sat_entries": first_neutral_update["source_sat_entries"],
        "source_action_sat_entries": first_action_update["source_sat_entries"],
        "source_action_branch_routine": action_branch["routine"],
        "source_action_branch_state_changes": action_branch["changed_player_state"],
        "source_updates_with_nonempty_action_sat": action_visible_updates,
        "full_animation_timing_verified": False,
        "megadrive_actor_pose": "existing idle pose; action pose not yet integrated",
        "megadrive_render": "software-rendered stage map and linked actor resource; not an emulator capture",
        "pce_render": "complete $42D8 source frame and SAT from the supplied static save with synthetic input",
        "comparison_image": output.name,
        "first_12_source_updates_montage": montage_path.name,
        "combat_hit_or_damage_confirmed": False,
    }
    (CAPTURES / "pce-action-vs-megadrive-current.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
