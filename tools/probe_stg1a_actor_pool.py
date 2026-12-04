#!/usr/bin/env python3
"""Inventory active STG1A actors across complete PCE source updates."""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_event_objects import make_system
from probe_stg1a_outer_loop import call_source_frame, parse_press_events
from probe_stg1a_stream import (
    STATE, SYSCARD, camera_position, initialize_room, player_position,
    write_work,
)

ROOT = Path(__file__).resolve().parents[1]
OUTER_FRAME_ROUTINE = 0x42D8
ACTOR_SLOTS = 24


def active_actors(emu):
    actors = []
    for index in range(ACTOR_SLOTS):
        active_flags = emu.read(0x23D9 + index)
        object_type = emu.read(0x29CE + index)
        frame = emu.read(0x246F + index)
        if not (active_flags & 0x80) or not object_type or frame == 0xFF:
            continue
        x = emu.read(0x2569 + index) | (emu.read(0x2582 + index) << 8)
        y = emu.read(0x2537 + index) | (emu.read(0x2550 + index) << 8)
        actors.append({
            "slot": index,
            "type": object_type,
            "state": emu.read(0x26E0 + index),
            "animation": emu.read(0x243D + index),
            "frame": frame,
            "active_flags": active_flags,
            "class_flags": emu.read(0x23F2 + index),
            "x_12_4_raw": x,
            "y_12_4_raw": y,
        })
    return actors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument("--room", type=int, choices=(0, 1, 2, 3), default=0)
    parser.add_argument("--updates", type=int, default=600)
    parser.add_argument("--hold", type=lambda value: int(value, 0), default=0x20)
    parser.add_argument(
        "--hold-events", type=parse_press_events,
        help="held input masks as update:mask pairs; each mask persists until the next event",
    )
    parser.add_argument(
        "--continue-after-room-change", action="store_true",
        help="continue the same source input after the room index changes",
    )
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "build/stg1a-review-20261203/actor-pool/room0-right-to-exit.json",
    )
    args = parser.parse_args()
    if args.updates < 1:
        parser.error("--updates must be positive")
    if (args.hold_events and any(
            update < 1 or update > args.updates
            for update in args.hold_events)):
        parser.error("--hold-events updates must be within the requested replay")
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")

    state = parse(decompress(str(args.state)))
    if state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain resident STG1A data")
    emu = make_system(state, args.syscard.read_bytes())
    init_steps = initialize_room(emu, args.room)
    initial_room = emu.read(0x2379)
    initial_player = player_position(emu)
    initial_hp = emu.read(0x238D)
    previous_room = initial_room
    frames = []
    room_changes = []
    seen_types = set()
    hold_events = sorted((args.hold_events or {}).items())
    hold_event_index = 0
    active_hold = args.hold

    for update in range(1, args.updates + 1):
        while (hold_event_index < len(hold_events) and
               hold_events[hold_event_index][0] <= update):
            active_hold = hold_events[hold_event_index][1]
            hold_event_index += 1
        emu.cpu.zp_write(0x22, 0)
        emu.cpu.zp_write(0x23, active_hold)
        write_work(emu, 0x3039, 0)
        write_work(emu, 0x303A, active_hold)
        returned, cpu_steps, vblank_waits = call_source_frame(
            emu, OUTER_FRAME_ROUTINE)
        if not returned:
            break

        room = emu.read(0x2379)
        player_x, player_y = player_position(emu)
        camera_x, camera_y = camera_position(emu)
        actors = active_actors(emu)
        seen_types.update(actor["type"] for actor in actors)
        frames.append({
            "source_update": update,
            "room": room,
            "player_x_12_4_raw": player_x,
            "player_y_12_4_raw": player_y,
            "camera_x_12_4_raw": camera_x,
            "camera_y_12_4_raw": camera_y,
            "player_hp": emu.read(0x238D),
            "room_control_flags_21": emu.cpu.zp_read(0x21),
            "cpu_steps": cpu_steps,
            "synthetic_vblank_waits": vblank_waits,
            "active_actors": actors,
        })

        if room != previous_room:
            room_changes.append({
                "source_update": update,
                "from": previous_room,
                "to": room,
                "player_x_12_4_raw": player_x,
                "player_y_12_4_raw": player_y,
            })
            previous_room = room
            if not args.continue_after_room_change:
                break

    if emu.disc.reads:
        raise RuntimeError(f"unexpected disc reads: {emu.disc.reads}")
    report = {
        "source_state": str(args.state),
        "initializer": "$42A3",
        "initializer_cpu_steps": init_steps,
        "outer_frame_routine": "$42D8",
        "room_after_initializer": initial_room,
        "requested_updates": args.updates,
        "completed_updates": len(frames),
        "held_input": args.hold,
        "held_input_events": (
            {str(update): mask for update, mask in sorted(args.hold_events.items())}
            if args.hold_events is not None else {}
        ),
        "initial_player_12_4_raw": list(initial_player),
        "initial_player_hp": initial_hp,
        "actor_scan": (
            "slots 0..23; active when $23D9 bit 7 is set, type is nonzero, "
            "and current frame is not $FF"
        ),
        "active_types_seen": sorted(seen_types),
        "room_changes": room_changes,
        "disc_reads": emu.disc.reads,
        "scope": (
            "complete PCE source dispatcher with synthetic held input and "
            "harness-released VBlank waits; not a Mednafen gameplay movie"
        ),
        "frames": frames,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "completed_updates": report["completed_updates"],
        "active_types_seen": report["active_types_seen"],
        "room_changes": report["room_changes"],
        "initial_hp": initial_hp,
        "final_hp": emu.read(0x238D),
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
