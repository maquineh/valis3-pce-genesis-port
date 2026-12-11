#!/usr/bin/env python3
"""Record a natural STG1A area-4 Type 2 approach in source-frame order."""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_actor_pool import active_actors
from probe_stg1a_event_objects import make_system
from probe_stg1a_event_objects import initialize_source_sat
from probe_stg1a_outer_loop import OUTER_FRAME_MAX_STEPS
from probe_stg1a_stream import (
    STATE, SYSCARD, camera_position, initialize_room, write_work,
)

ROOT = Path(__file__).resolve().parents[1]
ROOM_INDEX = 0x2379
PLAYER_FRAME_ROUTINE = 0x42D8
RETURN_PC = 0x7FFF
VSYNC_WAIT_PC = 0xE3C4
SOUND_CALL_SKIPS = {0xC766: 0xC76B, 0xC7D8: 0xC7DD, 0xC803: 0xC806}


def call_source_frame_with_sound_skips(emu):
    """Release source VBlank waits and bypass only the three PSG calls."""
    initialize_source_sat(emu)
    emu.cpu.pc = PLAYER_FRAME_ROUTINE
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    skipped = 0
    for steps in range(OUTER_FRAME_MAX_STEPS):
        if emu.cpu.pc == RETURN_PC:
            return True, steps, skipped
        if emu.cpu.pc == VSYNC_WAIT_PC:
            write_work(emu, 0x2241, (emu.read(0x2241) + 1) & 0xFF)
        if emu.cpu.pc in SOUND_CALL_SKIPS:
            emu.cpu.pc = SOUND_CALL_SKIPS[emu.cpu.pc]
            skipped += 1
            continue
        emu.cpu.step()
        emu.steps += 1
    raise RuntimeError(
        f"${PLAYER_FRAME_ROUTINE:04X} did not return; PC=${emu.cpu.pc:04X}")


def position(emu, low, high):
    return emu.read(low) | (emu.read(high) << 8)


def frame_record(emu, update, hold, returned, steps=None, error=None):
    actors = active_actors(emu)
    for actor in actors:
        i = actor["slot"]
        actor["hp"] = (emu.read(0x2712 + i) << 8) | emu.read(0x26F9 + i)
        actor["hit_timer"] = emu.read(0x24EC + i)
        actor["collision_radii_px"] = [emu.read(0x2663 + i),
                                       emu.read(0x264A + i)]
        actor["contact_damage"] = emu.read(0x272B + i)
    return {
        "source_update": update,
        "held_input": hold,
        "room": emu.read(ROOM_INDEX),
        "player_x_12_4_raw": position(emu, 0x2568, 0x2581),
        "player_y_12_4_raw": position(emu, 0x2536, 0x254F),
        "camera_position_12_4_raw": list(camera_position(emu)),
        "player_hp": emu.read(0x238D),
        "player_damage_timer": emu.read(0x24EB),
        "player_dash_timer": emu.read(0x2398),
        "active_actors": actors,
        "source_frame_returned": returned,
        "cpu_steps": steps,
        "pc_after_frame": f"${emu.cpu.pc:04X}" if not returned else None,
        "error": error,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", type=Path, default=STATE)
    ap.add_argument("--syscard", type=Path, default=SYSCARD)
    ap.add_argument("--updates", type=int, default=400)
    ap.add_argument("--output", type=Path,
                    default=ROOT / "build/stg1a-review-20261203/actor-pool/type2-natural-encounter.json")
    args = ap.parse_args()
    if args.updates < 1:
        ap.error("--updates must be positive")
    if not args.state.is_file() or not args.syscard.is_file():
        ap.error("STG1A save and System Card ROM must both be available")
    state = parse(decompress(str(args.state)))
    if state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        ap.error("input save must contain resident STG1A data")
    emu = make_system(state, args.syscard.read_bytes())
    initialize_room(emu, 3)
    frames = []
    previous_signature = None
    checkpoints = []
    stop = None
    for update in range(1, args.updates + 1):
        hold = 0x20 if update <= 141 else 0x80 if update <= 180 else 0
        emu.cpu.zp_write(0x22, 0)
        emu.cpu.zp_write(0x23, hold)
        write_work(emu, 0x3039, 0)
        write_work(emu, 0x303A, hold)
        try:
            returned, steps, skipped = call_source_frame_with_sound_skips(emu)
        except RuntimeError as exc:
            record = frame_record(emu, update, hold, False, error=str(exc))
            frames.append(record)
            stop = {
                "source_update": update,
                "reason": "source frame did not return",
                "pc": f"${emu.cpu.pc:04X}",
                "message": str(exc),
            }
            break
        record = frame_record(emu, update, hold, returned, steps)
        record["skipped_sound_calls"] = skipped
        frames.append(record)
        signature = (
            record["room"], record["player_hp"],
            tuple((actor["slot"], actor["type"], actor["animation"],
                   actor["frame"], actor["active_flags"],
                   actor["class_flags"])
                  for actor in record["active_actors"]),
        )
        if update % 20 == 0 or signature != previous_signature:
            checkpoints.append({
                "source_update": update,
                "player": [record["player_x_12_4_raw"] / 16,
                           record["player_y_12_4_raw"] / 16],
                "player_hp": record["player_hp"],
                "actors": record["active_actors"],
            })
        previous_signature = signature
        if not returned:
            stop = {"source_update": update,
                    "reason": "source frame stopped before returning",
                    "pc": f"${emu.cpu.pc:04X}"}
            break
    report = {
        "source_state": str(args.state),
        "room": 3,
        "source_frame_routine": "$42D8",
        "route": [
            {"updates": "1-141", "input": "held RIGHT"},
            {"updates": "142-180", "input": "held LEFT"},
            {"updates": f"181-{args.updates}", "input": "neutral"},
        ],
        "scope": (
            "synthetic input over original PCE source updates with harness-"
            "released VBlank and three PSG call sites bypassed; this is a "
            "repeatable route, not a Mednafen gameplay movie"
        ),
        "completed_source_updates": sum(
            frame["source_frame_returned"] for frame in frames),
        "stop": stop,
        "checkpoints": checkpoints,
        "frames": frames,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "completed_source_updates": report["completed_source_updates"],
        "stop": stop,
        "last_frame": frames[-1] if frames else None,
        "checkpoints": checkpoints,
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
