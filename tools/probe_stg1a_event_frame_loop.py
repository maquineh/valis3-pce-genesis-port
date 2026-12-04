#!/usr/bin/env python3
"""Trace STG1A event slots and SAT through the PCE $42D8 frame wrapper."""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_action_loop import snapshot as frame_snapshot
from probe_stg1a_event_objects import snapshot as object_snapshot
from probe_stg1a_outer_loop import OUTER_FRAME_ROUTINE, call_source_frame
from extract_stg1a_event_objects import decode_frame
from probe_stg1a_stream import (
    ROOM_INDEX, STATE, SYSCARD, initialize_room, make_system, write_work,
)


ROOT = Path(__file__).resolve().parents[1]
OUTER_FRAME_MAX_STEPS = 1_000_000


def derive_sat_anchor(cdram, vram, emu, index, sat_entries):
    object_type = emu.read(0x29CE + index)
    frame = emu.read(0x246F + index)
    palette = cdram[0xA09C + object_type * 19 + 3]
    _image, _indexed, _descriptor, parts, _origin = decode_frame(
        cdram, vram, frame, palette)
    horizontal_flip = bool(emu.read(0x23F2 + index) & 0x80)
    component_anchors = []
    component_positions = []
    for part in parts:
        match = next((entry for entry in sat_entries
                      if entry["pattern"] == part["pattern"]), None)
        if match is None:
            continue
        expected_x = (-part["x"] - part["width"]
                      if horizontal_flip else part["x"])
        anchor = (match["screen_x"] - expected_x,
                  match["screen_y"] - part["y"])
        component_anchors.append(anchor)
        component_positions.append({
            "pattern": part["pattern"],
            "screen_x": match["screen_x"],
            "screen_y": match["screen_y"],
        })
    consistent = (len(component_anchors) == len(parts) and
                  bool(component_anchors) and
                  len(set(component_anchors)) == 1)
    return {
        "anchor_screen_pixels": (list(component_anchors[0])
                                  if consistent else None),
        "component_count": len(component_positions),
        "component_positions": component_positions,
        "components_share_anchor": consistent,
    }


def stationary_from(values):
    for index in range(1, len(values) - 1):
        if values[index] == values[index + 1] and all(
                value == values[index] for value in values[index:]):
            return index  # trace index equals the source update number
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument("--room", type=int, choices=(1, 2), default=2)
    parser.add_argument("--updates", type=int, default=400)
    parser.add_argument("--press", type=lambda value: int(value, 0), default=0,
                        help="one-update press buffer value")
    parser.add_argument("--hold", type=lambda value: int(value, 0), default=0,
                        help="held input buffer value for each update")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build/stg1a-review-20261203/event-objects/source-wrapper-room2.json")
    args = parser.parse_args()

    if args.updates < 1:
        parser.error("--updates must be positive")
    state = parse(decompress(str(args.state)))
    cdram = state["CDRAM"][2]
    if cdram[0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain the resident STG1A data")

    emu = make_system(state, args.syscard.read_bytes())
    init_steps = initialize_room(emu, args.room)
    object_indices = range(16, 24)
    traces = []

    def capture(frame, hit=0, hold=0):
        state = frame_snapshot(emu, frame, hit, hold)
        state["objects"] = {
            str(index): obj for index in object_indices
            if (obj := object_snapshot(emu, index))["object_type"]
        }
        for index, obj in ((int(index), obj)
                           for index, obj in state["objects"].items()):
            obj["source_sat_render"] = derive_sat_anchor(
                cdram, bytes(emu.vram), emu, index, state["source_sat"])
        state["room"] = emu.read(ROOM_INDEX)
        return state

    traces.append(capture(0))
    transition = None
    total_cpu_steps = 0
    for frame in range(1, args.updates + 1):
        hit = args.press if frame == 1 else 0
        emu.cpu.zp_write(0x23, args.hold)
        emu.cpu.zp_write(0x22, hit)
        write_work(emu, 0x3039, hit)
        write_work(emu, 0x303A, args.hold)
        returned, steps, vblank_waits = call_source_frame(
            emu, OUTER_FRAME_ROUTINE, max_steps=OUTER_FRAME_MAX_STEPS)
        total_cpu_steps += steps
        traces.append(capture(frame, hit, args.hold))
        traces[-1]["synthetic_vblank_waits"] = vblank_waits
        if not returned:
            transition = {
                "source_update": frame,
                "room": emu.read(ROOM_INDEX),
                "pc": f"${emu.cpu.pc:04X}",
                "source_routine": f"${OUTER_FRAME_ROUTINE:04X}",
            }
            break

    objects = {}
    for index in object_indices:
        positions = [trace["objects"].get(str(index)) for trace in traces]
        active = [position for position in positions if position is not None]
        if active:
            objects[str(index)] = {
                "start": active[0],
                "end": active[-1],
                "types_observed": sorted({position["object_type"]
                                           for position in active}),
                "first_stationary_source_update": stationary_from(
                    [position["y_12_4_raw"] for position in active]),
            }

    report = {
        "source_state": str(args.state),
        "room": args.room,
        "initializer": "$42A3",
        "initializer_cpu_steps": init_steps,
        "outer_frame_routine": f"${OUTER_FRAME_ROUTINE:04X}",
        "requested_source_updates": args.updates,
        "completed_source_updates": len(traces) - 1,
        "total_cpu_steps": total_cpu_steps,
        "synthetic_vblank_waits": sum(
            trace.get("synthetic_vblank_waits", 0) for trace in traces),
        "input": {
            "new_press_buffer_22": args.press,
            "held_buffer_23": args.hold,
            "press_duration_source_updates": 1,
        },
        "objects": objects,
        "transition": transition,
        "traces": traces,
        "scope": "complete $42D8 source wrapper per update, preceded by retail $D4B0 SAT initialization; source SAT components, derived screen anchors and event slots are sampled; inputs are synthetic and the static save is not a gameplay movie",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        key: value for key, value in report.items()
        if key not in ("traces", "frame_routines")
    }, indent=2))


if __name__ == "__main__":
    main()
