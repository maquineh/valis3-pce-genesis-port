#!/usr/bin/env python3
"""Trace STG1A action-button input through the original PCE frame loop."""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image

from pce_gfx import vce_word_to_rgb
from pce_state import decompress, parse
from render_pce_state import composite_sprites, render_background
from probe_stg1a_stream import (
    FRAME_ROUTINES, ROOM_INDEX, STATE, SYSCARD, call_source,
    camera_position, initialize_room, player_position, write_work,
)
from probe_stg1a_event_objects import initialize_source_sat

ROOT = Path(__file__).resolve().parents[1]
PLAYER_STATE = (
    0x2378, 0x238D, 0x2390, 0x2398, 0x2399, 0x239A, 0x239B,
    0x239C, 0x239D, 0x239E, 0x239F, 0x23A0, 0x23A5, 0x23A6,
    0x23A8, 0x23A9, 0x24A0, 0x24A1, 0x24B9, 0x243C, 0x240A,
    0x2455, 0x2487, 0x246E, 0x246F, 0x23D9, 0x23F2,
)


def snapshot(emu, source_update, hit, hold):
    player_x, player_y = player_position(emu)
    camera_x, camera_y = camera_position(emu)
    sat_count = max(0, (emu.read(0x202E) - 0x3E) * 256 + emu.read(0x202D)) // 8
    sat_bytes = min(sat_count * 8, 64 * 8)
    sat = []
    for offset in range(0, sat_bytes, 8):
        y, x, pattern, attributes = struct.unpack(
            "<4H", bytes(emu.read(0x3E00 + offset + byte)
                         for byte in range(8)))
        sat.append({
            "index": offset // 8,
            "x_raw": x,
            "y_raw": y,
            "screen_x": (x & 0x03FF) - 32,
            "screen_y": (y & 0x03FF) - 64,
            "pattern": pattern,
            "attributes": attributes,
        })
    return {
        "source_update": source_update,
        "hit_buffer_22": hit,
        "hold_buffer_23": hold,
        "room": emu.read(ROOM_INDEX),
        "player_x_12_4_raw": player_x,
        "player_y_12_4_raw": player_y,
        "camera_x_12_4_raw": camera_x,
        "camera_y_12_4_raw": camera_y,
        "source_sat_page": emu.read(0x202E),
        "source_sat_cursor": emu.read(0x202D),
        "source_sat_entries": sat_count,
        "source_sat": sat,
        "player_state": {f"${address:04X}": emu.read(address)
                         for address in PLAYER_STATE},
    }


def render_frame(emu, colors, output, include_sprites=True):
    """Render the current PCE viewport, optionally including its SAT list."""
    sat = bytearray(struct.pack("<4H", 0xFFFF, 0xFFFF, 0, 0) * 64)
    page = emu.read(0x202E)
    cursor = emu.read(0x202D)
    byte_count = max(0, (page - 0x3E) * 256 + cursor)
    sat_raw = bytes(emu.read(0x3E00 + offset)
                    for offset in range(min(byte_count, 64 * 8)))
    for offset in range(0, len(sat_raw) - 7, 8):
        y, x, pattern, attributes = struct.unpack_from("<4H", sat_raw, offset)
        screen_y = (y & 0x03FF) - 64
        screen_x = (x & 0x03FF) - 32
        if screen_y < 0 or screen_x < 0 or screen_y >= 512 or screen_x >= 512:
            screen_y = screen_x = 0xFFFF
        struct.pack_into("<4H", sat, offset, screen_y, screen_x,
                         pattern, attributes)

    scroll_x = emu.regs[7] & 0x01FF
    scroll_y = emu.regs[8] & 0x01FF
    background, opaque = render_background(
        bytes(emu.vram), colors, scroll_x, scroll_y)
    image = (composite_sprites(background, opaque, bytes(emu.vram),
                               colors, bytes(sat))
             if include_sprites else background)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument("--room", type=int, choices=(0, 1, 2, 3), default=3)
    parser.add_argument("--press", type=lambda value: int(value, 0), default=0x02)
    parser.add_argument("--hold", type=lambda value: int(value, 0), default=0)
    parser.add_argument("--updates", type=int, default=30)
    parser.add_argument("--run-area4-dispatch", action="store_true",
                        help="run $CE9E after initializing room 3")
    parser.add_argument("--trace-first-update-routines", action="store_true",
                        help="record player state before and after each PCE routine on update 1")
    parser.add_argument("--render-dir", type=Path,
                        help="also save each 256x224 PCE source viewport as PNG")
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "build/stg1a-review-20261203/action-input/room3-i-button.json",
    )
    args = parser.parse_args()
    if args.updates < 1:
        parser.error("--updates must be positive")
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")

    state = parse(decompress(str(args.state)))
    cdram = state["CDRAM"][2]
    if cdram[0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain resident STG1A data")
    colors = [vce_word_to_rgb(word) for (word,) in struct.iter_unpack(
        "<H", cdram[0xA264:0xA864])]

    # Reuse the retail frame probe's machine setup without reading disc sectors.
    from probe_stg1a_stream import make_system

    emu = make_system(state, args.syscard.read_bytes())
    init_steps = initialize_room(emu, args.room)
    area4_dispatch = None
    if args.run_area4_dispatch:
        if args.room != 3:
            parser.error("--run-area4-dispatch requires --room 3")
        returned, steps = call_source(emu, 0xCE9E, max_steps=1_000_000)
        area4_dispatch = {
            "routine": "$CE9E",
            "returned": returned,
            "cpu_steps": steps,
            "room": emu.read(ROOM_INDEX),
        }
        if not returned:
            parser.error("area 4 dispatcher did not return within 1,000,000 steps")
    traces = [snapshot(emu, 0, 0, 0)]
    transition = None
    total_cpu_steps = 0
    first_update_routine_trace = []

    for frame in range(1, args.updates + 1):
        # Start the SAT with the PCE's own routine before frame handlers run.
        initialize_source_sat(emu)
        hit = args.press if frame == 1 else 0
        hold = args.hold
        emu.cpu.zp_write(0x23, hold)
        emu.cpu.zp_write(0x22, hit)
        write_work(emu, 0x3039, hit)
        write_work(emu, 0x303A, hold)
        for entry in FRAME_ROUTINES:
            before = None
            if frame == 1 and args.trace_first_update_routines:
                before = {f"${address:04X}": emu.read(address)
                          for address in PLAYER_STATE}
                before.update({
                    "player_x": player_position(emu)[0],
                    "player_y": player_position(emu)[1],
                    "camera_x": camera_position(emu)[0],
                    "camera_y": camera_position(emu)[1],
                })
            returned, steps = call_source(emu, entry)
            total_cpu_steps += steps
            if before is not None:
                after = {f"${address:04X}": emu.read(address)
                         for address in PLAYER_STATE}
                after.update({
                    "player_x": player_position(emu)[0],
                    "player_y": player_position(emu)[1],
                    "camera_x": camera_position(emu)[0],
                    "camera_y": camera_position(emu)[1],
                })
                changed = {key: {"before": before[key], "after": after[key]}
                           for key in before if before[key] != after[key]}
                if changed:
                    first_update_routine_trace.append({
                        "routine": f"${entry:04X}",
                        "changed_player_state": changed,
                    })
            if not returned:
                transition = {
                    "source_update": frame,
                    "source_routine": f"${entry:04X}",
                    "pc": f"${emu.cpu.pc:04X}",
                    "room": emu.read(ROOM_INDEX),
                }
                break
        traces.append(snapshot(emu, frame, hit, hold))
        if args.render_dir:
            render_frame(emu, colors,
                         args.render_dir / f"frame_{frame:04d}.png")
        if transition:
            break

    report = {
        "source_state": str(args.state),
        "room_after_initializer": args.room,
        "initializer": "$42A3",
        "initializer_cpu_steps": init_steps,
        "area4_dispatch": area4_dispatch,
        "frame_routines": [f"${entry:04X}" for entry in FRAME_ROUTINES],
        "requested_updates": args.updates,
        "completed_updates": len(traces) - 1,
        "input": {
            "new_press_buffer_22": args.press,
            "held_buffer_23": args.hold,
            "press_duration_source_updates": 1,
        },
        "total_cpu_steps": total_cpu_steps,
        "transition": transition,
        "traces": traces,
        "first_update_routine_trace": first_update_routine_trace,
        "scope": (
            "synthetic controller input on the supplied static state; this is "
            "a source routine trace, not a gameplay movie or a confirmed "
            "combat hit/damage result"
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key != "traces"}, indent=2))


if __name__ == "__main__":
    main()
