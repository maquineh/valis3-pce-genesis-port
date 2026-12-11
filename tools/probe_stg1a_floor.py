#!/usr/bin/env python3
"""Sample STG1A's original PCE support collision by dropping the player.

The probe runs the retail input, physics/collision and position-commit routines
from the resident HuC6280 code. Each X sample starts above the floor and records
where the source engine stops the fall. It does not read disc sectors or emulate
combat, enemies, or a gameplay movie.
"""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_stream import (
    ROOM_INDEX, ROOM_INITIALIZER, STATE, SYSCARD, initialize_room,
    call_source, camera_position, player_position,
    signed8, write_u16, write_work,
)


ROOT = Path(__file__).resolve().parents[1]
EVENT_HANDLERS = {1: 0x6E46, 2: 0x6E5C}
PHYSICS_ROUTINES = (0x47C9, 0x4CD9, 0x62AD)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument("--room", type=int, choices=(0, 1, 2, 3), default=0)
    parser.add_argument("--start-x", type=int,
                        help="first absolute PCE world X in pixels")
    parser.add_argument("--end-x", type=int,
                        help="last absolute PCE world X in pixels")
    parser.add_argument("--step", type=int, default=8)
    parser.add_argument("--start-y", type=int, default=64)
    parser.add_argument("--max-updates", type=int, default=64)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build/stg1a-review-20261203/collision/room0-floor-profile.json")
    args = parser.parse_args()
    if args.step < 1 or args.max_updates < 1:
        parser.error("--step and --max-updates must be positive")
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")

    default_start_x = (2080 if args.room == 1 else
                       2720 if args.room == 2 else 0)
    default_end_x = (2304 if args.room == 1 else
                     3200 if args.room == 2 else
                     248 if args.room == 3 else 752)
    start_x = args.start_x if args.start_x is not None else default_start_x
    end_x = args.end_x if args.end_x is not None else default_end_x
    if end_x < start_x:
        parser.error("--end-x must be >= --start-x")

    state = parse(decompress(str(args.state)))
    if state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain the resident STG1A data")
    emu = __import__("probe_stg1a_stream").make_system(
        state, args.syscard.read_bytes())
    init_steps = initialize_room(emu, args.room)
    handler = EVENT_HANDLERS.get(args.room)
    handler_steps = call_source(emu, handler)[1] if handler is not None else None
    camera0_x, camera0_y = camera_position(emu)

    samples = []
    for world_x in range(start_x, end_x + 1, args.step):
        if args.room == 0:
            local_x = world_x - (camera0_x // 16)
            camera_px = max(0, min(512,
                                   ((local_x - 143) // 16) * 16))
            camera_px += camera0_x // 16
        else:
            camera_px = camera0_x // 16
        screen_x = world_x - camera_px
        world_y = args.start_y
        screen_y = world_y - camera0_y // 16

        write_u16(emu, 0x2568, 0x2581, world_x * 16)
        write_u16(emu, 0x2536, 0x254F, world_y * 16)
        write_work(emu, 0x29E6, camera_px * 16)
        write_work(emu, 0x29E7, (camera_px * 16) >> 8)
        write_work(emu, 0x2386, screen_x)
        write_work(emu, 0x238A, 0)
        write_work(emu, 0x2388, screen_y & 0xFF)
        write_work(emu, 0x2389, (screen_y >> 8) + 1)
        write_work(emu, 0x24A0, 0)
        write_work(emu, 0x24B9, 0)
        write_work(emu, 0x2398, 0)
        write_work(emu, 0x238D, 24)
        write_work(emu, 0x29EC, 0xFF)

        stable = 0
        previous_y = None
        landed = False
        updates = 0
        for updates in range(1, args.max_updates + 1):
            write_work(emu, 0x202D, 0)
            write_work(emu, 0x202E, 0x3E)
            emu.cpu.zp_write(0x23, 0)
            emu.cpu.zp_write(0x22, 0)
            emu.mem[0x1F0000 + (0x3039 - 0x2000)] = 0
            emu.mem[0x1F0000 + (0x303A - 0x2000)] = 0
            for entry in PHYSICS_ROUTINES:
                returned, _steps = call_source(emu, entry)
                if not returned:
                    break
            y_raw = player_position(emu)[1]
            velocity = signed8(emu.read(0x24A0))
            if y_raw == previous_y and velocity == 0:
                stable += 1
                if stable >= 3:
                    landed = True
                    break
            else:
                stable = 0
            previous_y = y_raw

        final_x, final_y = player_position(emu)
        samples.append({
            "world_x_pixels": world_x,
            "camera_x_pixels": camera_px,
            "screen_x_pixels": screen_x,
            "start_y_pixels": args.start_y,
            "floor_y_pixels": final_y / 16,
            "floor_y_raw_12_4": final_y,
            "vertical_speed_raw_signed": signed8(emu.read(0x24A0)),
            "updates": updates,
            "landed": landed,
            "final_world_x_raw_12_4": final_x,
        })

    report = {
        "source_state": str(args.state),
        "room": args.room,
        "initializer": "$42A3",
        "initializer_steps": init_steps,
        "event_handler": f"${handler:04X}" if handler is not None else None,
        "event_handler_steps": handler_steps,
        "physics_routines": [f"${entry:04X}" for entry in PHYSICS_ROUTINES],
        "coordinate_format": "PCE player arrays use 12.4 pixel fixed point",
        "scope": "original source support collision sampled by vertical drops; synthetic source updates, no gameplay movie",
        "samples": samples,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "room": args.room,
        "sample_count": len(samples),
        "landed_count": sum(sample["landed"] for sample in samples),
        "first_floor_y_pixels": samples[0]["floor_y_pixels"] if samples else None,
        "last_floor_y_pixels": samples[-1]["floor_y_pixels"] if samples else None,
        "output": str(args.output),
    }, indent=2))
    if emu.disc.reads:
        raise RuntimeError(f"source unexpectedly read sectors: {emu.disc.reads}")


if __name__ == "__main__":
    main()
