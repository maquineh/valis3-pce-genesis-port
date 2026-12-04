#!/usr/bin/env python3
"""Check PCE II damage against Type 2 during its natural STG1A approach."""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_event_objects import make_system
from probe_stg1a_stream import STATE, SYSCARD, initialize_room, write_work
from probe_stg1a_type2_combat import (
    actor_snapshot, read_u16, restore_live_state,
)
from probe_stg1a_type2_encounter import call_source_frame_with_sound_skips

ROOT = Path(__file__).resolve().parents[1]
PLAYER_FRAME_ROUTINE = 0x42D8
PLAYER_X_LOW, PLAYER_X_HIGH = 0x2568, 0x2581
PLAYER_Y_LOW, PLAYER_Y_HIGH = 0x2536, 0x254F
PLAYER_HP = 0x238D
PLAYER_ACTION = 0x243C
PCE_II_EDGE = 0x02
SETUP_UPDATES = 316
ACTION_UPDATES = 25


def run_source_updates(emu, first_update, count, action):
    frames = []
    for offset in range(count):
        source_update = first_update + offset
        hit = PCE_II_EDGE if action and offset == 0 else 0
        emu.cpu.zp_write(0x22, hit)
        emu.cpu.zp_write(0x23, 0)
        write_work(emu, 0x3039, hit)
        write_work(emu, 0x303A, 0)
        returned, steps, skipped = call_source_frame_with_sound_skips(emu)
        if not returned:
            raise RuntimeError(
                f"source update {source_update} did not return at ${emu.cpu.pc:04X}")
        actor = actor_snapshot(emu)
        frames.append({
            "source_update": source_update,
            "player_position_raw_12_4": [
                read_u16(emu, PLAYER_X_LOW, PLAYER_X_HIGH),
                read_u16(emu, PLAYER_Y_LOW, PLAYER_Y_HIGH)],
            "player_hp": emu.read(PLAYER_HP),
            "player_action_state": emu.read(PLAYER_ACTION),
            "actor_hp": actor["hp"],
            "actor_hit_timer": actor["hit_timer"],
            "actor_active_flags": actor["active_flags"],
            "actor_class_flags": actor["class_flags"],
            "actor_position_raw_12_4": actor["position_raw_12_4"],
            "actor_animation_frame": [actor["animation"], actor["frame"]],
            "cpu_steps": steps,
            "skipped_sound_calls": skipped,
        })
    return frames


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", type=Path, default=STATE)
    ap.add_argument("--syscard", type=Path, default=SYSCARD)
    ap.add_argument("--output", type=Path,
                    default=ROOT / "build/stg1a-review-20261203/collision/type2-pce-ii-action.json")
    args = ap.parse_args()
    if not args.state.is_file() or not args.syscard.is_file():
        ap.error("STG1A state and System Card ROM must both be available")
    static_state = parse(decompress(str(args.state)))
    if static_state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        ap.error("input state must contain resident STG1A data")
    syscard = args.syscard.read_bytes()

    setup = make_system(static_state, syscard)
    initialize_room(setup, 3)
    for update in range(1, SETUP_UPDATES + 1):
        hold = 0x20 if update <= 141 else 0x80 if update <= 180 else 0
        setup.cpu.zp_write(0x22, 0)
        setup.cpu.zp_write(0x23, hold)
        write_work(setup, 0x3039, 0)
        write_work(setup, 0x303A, hold)
        returned, _steps, _skipped = call_source_frame_with_sound_skips(setup)
        if not returned:
            raise RuntimeError(
                f"setup update {update} did not return at ${setup.cpu.pc:04X}")
    initial_actor = actor_snapshot(setup)
    if initial_actor["type"] != 2 or not initial_actor["active_flags"] & 0x80:
        raise RuntimeError(f"Type 2 is not active after update {SETUP_UPDATES}: {initial_actor}")
    player_before = {
        "position_raw_12_4": [
            read_u16(setup, PLAYER_X_LOW, PLAYER_X_HIGH),
            read_u16(setup, PLAYER_Y_LOW, PLAYER_Y_HIGH)],
        "hp": setup.read(PLAYER_HP),
    }
    live_ram = bytes(setup.mem[0x1F0000:0x1F2000])

    cases = []
    for name, action in (("PCE II", True), ("neutral control", False)):
        emu = restore_live_state(static_state, syscard, live_ram)
        frames = run_source_updates(
            emu, SETUP_UPDATES + 1, ACTION_UPDATES, action)
        cases.append({
            "name": name,
            "pce_ii_edge": PCE_II_EDGE if action else 0,
            "updates": frames,
            "actor_hp_start": initial_actor["hp"],
            "actor_hp_end": frames[-1]["actor_hp"],
            "actor_hp_changed": any(
                frame["actor_hp"] != initial_actor["hp"] for frame in frames),
            "max_actor_hit_timer": max(
                frame["actor_hit_timer"] for frame in frames),
            "player_hp_start": player_before["hp"],
            "player_hp_end": frames[-1]["player_hp"],
        })

    report = {
        "source_state": str(args.state),
        "setup": {
            "room": 3,
            "frame_routine": f"${PLAYER_FRAME_ROUTINE:04X}",
            "source_updates": SETUP_UPDATES,
            "input_route": [
                {"updates": "1-141", "hold": "RIGHT"},
                {"updates": "142-180", "hold": "LEFT"},
                {"updates": "181-316", "hold": "neutral"},
            ],
            "player": player_before,
            "actor": initial_actor,
            "disc_reads": list(getattr(setup.disc, "reads", ())),
        },
        "action": {
            "pce_new_press_buffer": "$22",
            "pce_ii_value": "$02",
            "updates_observed": ACTION_UPDATES,
            "first_action_source_update": SETUP_UPDATES + 1,
        },
        "scope": (
            "complete original PCE source updates from the supplied static save; "
            "the player and Type 2 remain at their natural in-area positions; "
            "the two cases begin from the same live source state; VBlank is "
            "released and three known PSG calls are bypassed by the harness"
        ),
        "cases": cases,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({
        "player_before": player_before,
        "actor_before": initial_actor,
        "cases": [{key: case[key] for key in (
            "name", "actor_hp_start", "actor_hp_end", "actor_hp_changed",
            "max_actor_hit_timer", "player_hp_end")}
                   for case in cases],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
