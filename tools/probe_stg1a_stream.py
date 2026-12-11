#!/usr/bin/env python3
"""Capture STG1A as the original PCE streams its long room maps.

This uses the room initializer and the retail per-frame routines from the
resident HuC6280 code. The static Mednafen state does not contain a gameplay
movie, so controls are supplied as a repeatable input for the requested number
of PCE source updates. Captures are source-rendered 320x240 windows suitable
for comparing the Mega Drive's wider H40 viewport.
"""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

from pce_gfx import bg_tile_pixels, vce_word_to_rgb
from pce_state import decompress, parse
from render_pce_state import render_background
from probe_stg1a_event_objects import (
    EVENTS, ROOM_HANDLERS, ROOM_INITIALIZER, STATE, SYSCARD,
    call, initialize_source_sat, make_system,
)


ROOT = Path(__file__).resolve().parents[1]
ROOM_INDEX = 0x2379
RETURN_PC = 0x7FFF
TRANSFER_PC = 0xE3C4
AREA4_DISPATCH_PC = 0xCE9E
FRAME_ROUTINES = (
    0x51F6, 0x47C9, 0x4CD9, 0x78E8, 0x4FC4, 0x55F4, 0x584D, 0x62AD,
    0xC15E, 0xC524, 0xC23C, 0x6CC3, 0x6B1F, 0xC41C, 0xC667, 0xC65B,
    0xCCF0, 0x4584, 0x5CC8, 0xC822, 0xC11B, 0x5B71, 0x6741, 0x514B,
    0xC105, 0x5450, 0x5B4D, 0x68ED,
)
INPUT_BITS = {"right": 0x20, "left": 0x80, "up": 0x10, "down": 0x40,
              "jump": 0x01}


def read_u16(emu, low_address, high_address):
    return emu.read(low_address) | (emu.read(high_address) << 8)


def write_work(emu, address, value):
    emu.mem[0x1F0000 + (address - 0x2000)] = value & 0xFF


def write_u16(emu, low_address, high_address, value):
    write_work(emu, low_address, value)
    write_work(emu, high_address, value >> 8)


def signed8(value):
    return value - 0x100 if value & 0x80 else value


def call_source(emu, entry, max_steps=200_000):
    """Call one retail routine, stopping at the source's CD handoff."""
    emu.cpu.pc = entry
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    for steps in range(max_steps):
        if emu.cpu.pc == RETURN_PC:
            return True, steps
        if emu.cpu.pc == TRANSFER_PC:
            return False, steps
        emu.cpu.step()
        emu.steps += 1
    raise RuntimeError(f"${entry:04X} did not return; PC=${emu.cpu.pc:04X}")


def player_position(emu):
    # The player uses the same split low/high coordinate arrays as events.
    x = read_u16(emu, 0x2568, 0x2581)
    y = read_u16(emu, 0x2536, 0x254F)
    return x, y


def camera_position(emu):
    return (read_u16(emu, 0x29E6, 0x29E7),
            read_u16(emu, 0x29E8, 0x29E9))


def render_320(vram, colors, scroll_x, scroll_y, cache):
    image = Image.new("RGB", (320, 240))
    pixels = image.load()
    for y in range(240):
        world_y = (scroll_y + y) & 0x1FF
        bat_y, tile_y = divmod(world_y, 8)
        for x in range(320):
            world_x = (scroll_x + x) & 0x1FF
            bat_x, tile_x = divmod(world_x, 8)
            entry = int.from_bytes(
                vram[(bat_y * 64 + bat_x) * 2:(bat_y * 64 + bat_x) * 2 + 2],
                "little")
            tile_id, palette = entry & 0x0FFF, entry >> 12
            tile = cache.get(tile_id)
            if tile is None:
                base = tile_id * 32
                tile = bg_tile_pixels(vram[base:base + 32])
                cache[tile_id] = tile
            color = tile[tile_y][tile_x]
            pixels[x, y] = colors[palette * 16 + color if color else 0]
    return image


def capture_map_cells(vram, scroll_x, scroll_y, map_x, map_y, frame, cells):
    for row in range(30):
        bat_y = ((scroll_y + row * 8) >> 3) & 63
        world_row = map_y + row
        for col in range(40):
            bat_x = ((scroll_x + col * 8) >> 3) & 63
            entry = int.from_bytes(
                vram[(bat_y * 64 + bat_x) * 2:(bat_y * 64 + bat_x) * 2 + 2],
                "little")
            key = f"{world_row},{map_x + col}"
            value = cells.setdefault(key, {"x": map_x + col, "y": world_row,
                                           "entries": []})
            if not value["entries"] or value["entries"][-1]["word"] != entry:
                value["entries"].append({"word": entry, "frame": frame})
            # The PCE exposes 32 BAT columns (256 pixels). Columns 32-39 in
            # this 320-pixel diagnostic render are lookahead, not a source
            # screenshot. Remember the last value seen inside the real window.
            if col < 32 and row < 28:
                value["pce_source_window"] = {"word": entry, "frame": frame}


def event_initializer(state, emu, room):
    if room not in ROOM_HANDLERS:
        return None
    return call(emu, ROOM_HANDLERS[room])


def initialize_room(emu, room):
    """Stop area 4's special initializer at its dispatch instead of running it."""
    emu.mem[0x1F0000 + (ROOM_INDEX - 0x2000)] = room
    if room != 3:
        return call(emu, ROOM_INITIALIZER)

    emu.cpu.pc = ROOM_INITIALIZER
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    for steps in range(200_000):
        if emu.cpu.pc in (RETURN_PC, AREA4_DISPATCH_PC, TRANSFER_PC):
            return steps
        emu.cpu.step()
        emu.steps += 1
    raise RuntimeError(f"${ROOM_INITIALIZER:04X} did not initialize room 3")


def render_labelled(image, label):
    output = image.copy()
    ImageDraw.Draw(output).rectangle((0, 0, 142, 14), fill=(0, 0, 0))
    ImageDraw.Draw(output).text((3, 2), label, fill=(255, 255, 255))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument("--room", type=int, choices=(0, 1, 2, 3), default=0)
    parser.add_argument("--updates", type=int, default=120,
                        help="number of original 60 Hz PCE source updates")
    parser.add_argument("--direction", choices=(*INPUT_BITS, "none"),
                        default="right")
    parser.add_argument("--jump-hold", type=int, default=0,
                        help="hold jump for this many source updates at frame 1")
    parser.add_argument("--sweep-axis", choices=("x", "y"),
                        help="step the source camera by 16 pixels per update")
    parser.add_argument("--sweep-end-pixels", type=int,
                        help="absolute PCE camera coordinate at the end of a sweep")
    parser.add_argument("--sweep-anchor-x", type=int, default=143,
                        help="hold Valis at this screen X during a camera sweep")
    parser.add_argument("--sweep-anchor-y", type=int,
                        help="hold Valis at this screen Y during a camera sweep")
    parser.add_argument("--capture-every", type=int, default=10,
                        help="save a 320x240 image every N source updates")
    parser.add_argument("--save-vram-snapshots", action="store_true",
                        help="save a 64 KiB source VRAM image with each captured frame")
    parser.add_argument("--out-dir", type=Path,
                        default=ROOT / "build/stg1a-review-20261203/live-stream/room0")
    args = parser.parse_args()
    if args.capture_every < 1 or (not args.sweep_axis and args.updates < 1):
        parser.error("--updates and --capture-every must be positive")
    if bool(args.sweep_axis) != (args.sweep_end_pixels is not None):
        parser.error("--sweep-axis and --sweep-end-pixels must be used together")
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")

    state = parse(decompress(str(args.state)))
    if state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain the resident STG1A data")
    emu = make_system(state, args.syscard.read_bytes())
    init_steps = initialize_room(emu, args.room)
    handler_steps = event_initializer(state, emu, args.room)
    camera0_x, camera0_y = camera_position(emu)
    player0_x, player0_y = player_position(emu)
    sweep_targets = []
    anchor_x = args.sweep_anchor_x
    anchor_y = (args.sweep_anchor_y if args.sweep_anchor_y is not None else
                (player0_y - camera0_y) // 16)
    if args.sweep_axis:
        start = (camera0_x if args.sweep_axis == "x" else camera0_y) // 16
        end = args.sweep_end_pixels
        if end < start:
            parser.error("sweep end must be >= the initial camera")
        sweep_targets = list(range(start + 16, end + 1, 16))
        if not sweep_targets or sweep_targets[-1] != end:
            if end > start:
                sweep_targets.append(end)
        if not sweep_targets:
            parser.error("sweep must advance the camera at least 16 pixels")
        args.updates = len(sweep_targets)

    palette_raw = state["CDRAM"][2][0xA264:0xA464]
    if len(palette_raw) != 512:
        parser.error("retail STG1A palette is missing")
    colors = [vce_word_to_rgb(word) for (word,) in
              struct.iter_unpack("<H", palette_raw)]
    tile_cache = {}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = args.out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    pce_frames_dir = args.out_dir / "pce-viewport-256x224"
    pce_frames_dir.mkdir(parents=True, exist_ok=True)
    vram_snapshots_dir = args.out_dir / "vram-snapshots"
    if args.sweep_axis or args.save_vram_snapshots:
        vram_snapshots_dir.mkdir(parents=True, exist_ok=True)
    cell_records = {}
    records = []
    contact_images = []
    input_hold = INPUT_BITS.get(args.direction, 0)
    completed_updates = 0
    last_captured_frame = 0
    last_complete = None
    transition = None

    def capture(frame, vram, scroll_x, scroll_y):
        image = render_320(vram, colors, scroll_x, scroll_y, tile_cache)
        name = f"frame_{frame:04d}.png"
        image.save(frames_dir / name)
        if args.sweep_axis or args.save_vram_snapshots:
            (vram_snapshots_dir / f"frame_{frame:04d}.bin").write_bytes(vram)
        pce_image, _ = render_background(vram, colors, scroll_x, scroll_y)
        pce_image.save(pce_frames_dir / name)
        contact_images.append((frame, image.copy()))

    if args.sweep_axis:
        initial_vram = bytes(emu.vram)
        initial_scroll_x = (camera0_x >> 4) & 0x1FF
        initial_scroll_y = ((camera0_y >> 4) + 56) & 0x1FF
        capture_map_cells(initial_vram, initial_scroll_x, initial_scroll_y,
                          0, 0, 0, cell_records)
        records.append({
            "source_update": 0,
            "room": args.room,
            "hold": 0,
            "hit": 0,
            "player_x_12_4": player0_x,
            "player_y_12_4": player0_y,
            "horizontal_speed_raw_signed": signed8(emu.read(0x24B9)),
            "vertical_speed_raw_signed": signed8(emu.read(0x24A0)),
            "player_state_2398": emu.read(0x2398),
            "player_state_238D": emu.read(0x238D),
            "player_screen_x_pixels": (player0_x - camera0_x) / 16,
            "player_screen_y_pixels": (player0_y - camera0_y) / 16,
            "camera_x_12_4": camera0_x,
            "camera_y_12_4": camera0_y,
            "render_scroll": [initial_scroll_x, initial_scroll_y],
            "vdc_scroll": [emu.regs[7] & 0x3FF, emu.regs[8] & 0x1FF],
            "stream_cursor": [emu.read(0x29EA), emu.read(0x29EB)],
        })
        capture(0, initial_vram, initial_scroll_x, initial_scroll_y)
        last_captured_frame = 0
        last_complete = (initial_vram, initial_scroll_x, initial_scroll_y)

    for frame in range(1, args.updates + 1):
        # Run the source's SAT/page/$309A initializer before frame handlers.
        initialize_source_sat(emu)
        if args.sweep_axis:
            camera_pixels = sweep_targets[frame - 1]
            target_x = camera_pixels * 16 if args.sweep_axis == "x" else camera0_x
            target_y = camera_pixels * 16 if args.sweep_axis == "y" else camera0_y
            write_u16(emu, 0x29E6, 0x29E7, target_x)
            write_u16(emu, 0x29E8, 0x29E9, target_y)
            target_player_x = target_x + anchor_x * 16
            target_player_y = target_y + anchor_y * 16
            write_u16(emu, 0x2568, 0x2581, target_player_x)
            write_u16(emu, 0x2536, 0x254F, target_player_y)
            write_work(emu, 0x2386, anchor_x)
            write_work(emu, 0x238A, 0)
            write_work(emu, 0x2388, anchor_y & 0xFF)
            write_work(emu, 0x2389, (anchor_y >> 8) + 1)
            write_work(emu, 0x29EC, 0xFF)
            hold = hit = 0
        else:
            hold = input_hold
            if args.jump_hold and frame <= args.jump_hold:
                hold |= INPUT_BITS["jump"]
            hit = INPUT_BITS["jump"] if frame == 1 and args.jump_hold else 0
        emu.cpu.zp_write(0x23, hold)
        emu.cpu.zp_write(0x22, hit)
        # Some room initializers switch $47C9 to the game's controller buffer
        # at $3039/$303A; room 0 uses the zero-page mirror directly. Feed both
        # representations so the same synthetic input works after room setup.
        emu.mem[0x1F0000 + (0x3039 - 0x2000)] = hit
        emu.mem[0x1F0000 + (0x303A - 0x2000)] = hold
        for entry in FRAME_ROUTINES:
            returned, _steps = call_source(emu, entry)
            if not returned:
                transition = {
                    "source_update": frame,
                    "from_room": args.room,
                    "to_room": emu.read(ROOM_INDEX),
                    "pc": f"${TRANSFER_PC:04X}",
                    "source_routine": f"${entry:04X}",
                }
                break
        if transition:
            break

        vram = bytes(emu.vram)
        player_x, player_y = player_position(emu)
        camera_x, camera_y = camera_position(emu)
        # The retail VDC page scroll begins at BAT row 7 (56 px); room camera
        # coordinates are 12.4 fixed-point pixels and wrap through the 64x64 BAT.
        scroll_x = (camera_x >> 4) & 0x1FF
        scroll_y = ((camera_y >> 4) + 56) & 0x1FF
        local_map_x = (camera_x - camera0_x) // (16 * 8)
        local_map_y = (camera_y - camera0_y) // (16 * 8)
        capture_map_cells(vram, scroll_x, scroll_y, local_map_x,
                          local_map_y, frame, cell_records)

        record = {
            "source_update": frame,
            "room": emu.read(ROOM_INDEX),
            "hold": hold,
            "hit": hit,
            "player_x_12_4": player_x,
            "player_y_12_4": player_y,
            "horizontal_speed_raw_signed": signed8(emu.read(0x24B9)),
            "vertical_speed_raw_signed": signed8(emu.read(0x24A0)),
            "player_state_2398": emu.read(0x2398),
            "player_state_238D": emu.read(0x238D),
            "player_screen_x_pixels": (player_x - camera_x) / 16,
            "player_screen_y_pixels": (player_y - camera_y) / 16,
            "camera_x_12_4": camera_x,
            "camera_y_12_4": camera_y,
            "render_scroll": [scroll_x, scroll_y],
            "vdc_scroll": [emu.regs[7] & 0x3FF, emu.regs[8] & 0x1FF],
            "stream_cursor": [emu.read(0x29EA), emu.read(0x29EB)],
        }
        records.append(record)
        completed_updates = frame
        last_complete = (vram, scroll_x, scroll_y)
        if frame == 1 or frame % args.capture_every == 0 or frame == args.updates:
            capture(frame, vram, scroll_x, scroll_y)
            last_captured_frame = frame

    if last_complete and last_captured_frame != completed_updates:
        vram, scroll_x, scroll_y = last_complete
        image = render_320(vram, colors, scroll_x, scroll_y, tile_cache)
        name = f"frame_{completed_updates:04d}.png"
        image.save(frames_dir / name)
        if args.sweep_axis or args.save_vram_snapshots:
            (vram_snapshots_dir / f"frame_{completed_updates:04d}.bin").write_bytes(vram)
        pce_image, _ = render_background(vram, colors, scroll_x, scroll_y)
        pce_image.save(pce_frames_dir / name)
        contact_images.append((completed_updates, image.copy()))

    final_camera = ([records[-1]["camera_x_12_4"],
                     records[-1]["camera_y_12_4"]]
                    if records else list(camera_position(emu)))
    final_player = ([records[-1]["player_x_12_4"],
                     records[-1]["player_y_12_4"]]
                    if records else list(player_position(emu)))
    final_vdc = (records[-1]["vdc_scroll"] if records else
                 [emu.regs[7] & 0x3FF, emu.regs[8] & 0x1FF])
    report = {
        "source_state": str(args.state),
        "room": args.room,
        "initializer": "$42A3",
        "initializer_steps": init_steps,
        "event_handler_steps": handler_steps,
        "requested_source_updates": args.updates,
        "source_updates": completed_updates,
        "mode": "camera_sweep" if args.sweep_axis else "held_input",
        "input_direction": "none" if args.sweep_axis else args.direction,
        "jump_hold_updates": args.jump_hold,
        "sweep_axis": args.sweep_axis,
        "sweep_end_pixels": args.sweep_end_pixels,
        "sweep_anchor_pixels": [anchor_x, anchor_y] if args.sweep_axis else None,
        "camera_initial_12_4": [camera0_x, camera0_y],
        "camera_final_12_4": final_camera,
        "player_final_12_4": final_player,
        "vdc_final_scroll": final_vdc,
        "map_cell_count": len(cell_records),
        "map_cell_conflicts": sum(len(cell["entries"]) > 1
                                   for cell in cell_records.values()),
        "transition": transition,
        "scope": "original source frame routines with synthetic held input; no gameplay movie",
    }
    (args.out_dir / "source-updates.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "runtime-vram.bin").write_bytes(bytes(emu.vram))
    (args.out_dir / "runtime-bat.bin").write_bytes(bytes(emu.vram[:0x2000]))
    (args.out_dir / "streamed-map-cells.json").write_text(
        json.dumps({"room": args.room, "cells": list(cell_records.values())},
                   indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")

    columns = 4
    thumb_w, thumb_h, label_h = 160, 120, 18
    rows = (len(contact_images) + columns - 1) // columns
    contact = Image.new("RGB", (columns * thumb_w,
                                rows * (thumb_h + label_h)), (24, 24, 28))
    draw = ImageDraw.Draw(contact)
    for index, (frame, image) in enumerate(contact_images):
        x = (index % columns) * thumb_w
        y = (index // columns) * (thumb_h + label_h)
        contact.paste(image.resize((thumb_w, thumb_h)), (x, y))
        draw.text((x + 3, y + thumb_h + 2), f"PCE update {frame}",
                  fill=(230, 230, 230))
    contact.save(args.out_dir / "contact-sheet.png")
    print(json.dumps(report, indent=2))
    if emu.disc.reads:
        raise RuntimeError(f"source unexpectedly read sectors: {emu.disc.reads}")


if __name__ == "__main__":
    main()
