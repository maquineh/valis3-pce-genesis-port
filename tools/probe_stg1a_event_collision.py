#!/usr/bin/env python3
"""Probe PCE contact and dash collision eligibility for STG1A event actors.

The routine under test is the original $C23C player/event collision path. The
static STG1A save sets room-control bits that bypass it, so this diagnostic
clears only that global gate, aligns the player with each source collision
center, and preserves the event actor's original class flags.
"""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_event_objects import (
    ROOM_HANDLERS, call, make_system,
)
from probe_stg1a_outer_loop import call_source_frame
from probe_stg1a_stream import (
    STATE, SYSCARD, initialize_room, write_u16, write_work,
)

ROOT = Path(__file__).resolve().parents[1]
OUTER_FRAME_ROUTINE = 0x42D8
PLAYER_CONTACT_ROUTINE = 0xC23C
EVENT_ACTORS = {
    1: ((22, 16), (23, 17)),
    2: ((21, 22), (22, 19), (23, 20)),
}
GLOBAL_COLLISION_GATE = 0x0C


def raw_word(emu, low_address, high_address):
    return emu.read(low_address) | (emu.read(high_address) << 8)


def signed8(value):
    return value - 0x100 if value & 0x80 else value


def source_actor(emu, index):
    x_center = (signed8(emu.read(0x2631 + index)) << 4) + raw_word(
        emu, 0x2870 + index, 0x2889 + index)
    y_center = (signed8(emu.read(0x2618 + index)) << 4) + raw_word(
        emu, 0x283E + index, 0x2857 + index)
    return {
        "slot": index,
        "type": emu.read(0x29CE + index),
        "active_flags_23D9": emu.read(0x23D9 + index),
        "class_flags_23F2": emu.read(0x23F2 + index),
        "animation_frame_246F": emu.read(0x246F + index),
        "collision_center_x_12_4": x_center,
        "collision_center_y_12_4": y_center,
        "collision_x_offset_2631": signed8(emu.read(0x2631 + index)),
        "collision_y_offset_2618": signed8(emu.read(0x2618 + index)),
        "collision_x_radius_2663": emu.read(0x2663 + index),
        "collision_y_radius_264A": emu.read(0x264A + index),
        "player_contact_damage_272B": emu.read(0x272B + index),
        "enemy_hp_low_26F9": emu.read(0x26F9 + index),
        "enemy_hp_high_2712": emu.read(0x2712 + index),
        "enemy_hit_timer_24EC": emu.read(0x24EC + index),
        "source_animation_timer_2505": emu.read(0x2505 + index),
        "source_contact_timer_251E": emu.read(0x251E + index),
    }


def setup_room(state, syscard, room):
    emu = make_system(state, syscard)
    initialize_room(emu, room)
    call(emu, ROOM_HANDLERS[room])
    # Type 16 is spawned during the second complete room-1 update. Room 2's
    # event handler creates all three actors before its first full update.
    updates = 2 if room == 1 else 1
    for _ in range(updates):
        returned, _steps, _waits = call_source_frame(emu, OUTER_FRAME_ROUTINE)
        if not returned:
            raise RuntimeError(f"room {room} frame stopped before returning")
    if emu.disc.reads:
        raise RuntimeError(f"room {room} unexpectedly read disc sectors")
    return emu, updates


def snapshot_collision_state(emu, index):
    return {
        "player_hp_238D": emu.read(0x238D),
        "player_damage_timer_24EB": emu.read(0x24EB),
        "player_dash_timer_2398": emu.read(0x2398),
        "event_active_flags_23D9": emu.read(0x23D9 + index),
        "event_class_flags_23F2": emu.read(0x23F2 + index),
        "event_hp_low_26F9": emu.read(0x26F9 + index),
        "event_hp_high_2712": emu.read(0x2712 + index),
        "event_hit_timer_24EC": emu.read(0x24EC + index),
    }


def run_case(state, syscard, room, index, object_type, dash):
    emu, source_updates = setup_room(state, syscard, room)
    actor = source_actor(emu, index)
    if actor["type"] != object_type:
        raise RuntimeError(
            f"room {room} slot {index}: expected type {object_type}, "
            f"found {actor['type']}"
        )
    if not actor["active_flags_23D9"] & 0x80:
        raise RuntimeError(f"room {room} slot {index} is not active")
    if not actor["class_flags_23F2"] & 0x40:
        raise RuntimeError(
            f"room {room} type {object_type} lacks source collision skip bit"
        )

    initial_gate = emu.cpu.zp_read(0x21)
    emu.cpu.zp_write(0x21, initial_gate & ~GLOBAL_COLLISION_GATE)
    initial_player_flags = emu.cpu.zp_read(0x26)
    emu.cpu.zp_write(0x26, initial_player_flags & ~0x50)
    write_work(emu, 0x24EB, 0)
    write_work(emu, 0x23A0, 0)
    write_work(emu, 0x238D, 24)
    write_work(emu, 0x2398, 1 if dash else 0)

    # $C23C places the standing player's collision center 24 px above its
    # source Y coordinate; during the dash it uses an 8 px offset.
    player_y_offset = 8 if dash else 24
    player_x = actor["collision_center_x_12_4"]
    player_y = actor["collision_center_y_12_4"] + player_y_offset * 16
    write_u16(emu, 0x2568, 0x2581, player_x)
    write_u16(emu, 0x2536, 0x254F, player_y)
    before = snapshot_collision_state(emu, index)
    steps = call(emu, PLAYER_CONTACT_ROUTINE)
    after = snapshot_collision_state(emu, index)
    if emu.disc.reads:
        raise RuntimeError(f"room {room} collision path read disc sectors")

    return {
        "room_index": room,
        "source_setup_updates": source_updates,
        "event_actor": actor,
        "mode": "dash-hit" if dash else "standing-contact",
        "diagnostic_overrides": {
            "cleared_global_gate_mask_21": f"${GLOBAL_COLLISION_GATE:02X}",
            "original_zp21": initial_gate,
            "zp21_after_gate_clear": emu.cpu.zp_read(0x21),
            "cleared_player_flag_mask_26": "$50",
            "original_flags_26": initial_player_flags,
            "aligned_player_collision_center_12_4": [player_x, player_y -
                                                     player_y_offset * 16],
            "preserved_event_class_flags": True,
        },
        "routine": "$C23C",
        "routine_cpu_steps": steps,
        "before": before,
        "after": after,
        "changed": before != after,
        "source_filter": (
            "$C2A7 tests $23F2,X bit $40 and skips that event actor; "
            "$C795 tests mask $41 before applying dash damage"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "build/stg1a-review-20261203/collision/event-actor-contact.json",
    )
    args = parser.parse_args()
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")
    state = parse(decompress(str(args.state)))
    if state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain resident STG1A data")
    syscard = args.syscard.read_bytes()

    cases = [
        run_case(state, syscard, room, index, object_type, dash)
        for room, actors in EVENT_ACTORS.items()
        for index, object_type in actors
        for dash in (False, True)
    ]
    report = {
        "source_state": str(args.state),
        "source_routines": {
            "player_event_collision": "$C23C",
            "event_contact_scan": "$C2A7",
            "dash_damage": "$C795",
            "normal_contact_damage": "$C728",
        },
        "scope": (
            "isolated source collision routine with source event actors and "
            "synthetic exact-center overlap; static-save room gate is cleared "
            "for this diagnostic and actor flags are preserved"
        ),
        "cases": cases,
        "summary": {
            "case_count": len(cases),
            "changed_case_count": sum(case["changed"] for case in cases),
            "event_type_collision_skip_mask": "$40",
            "dash_damage_skip_mask": "$41",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
