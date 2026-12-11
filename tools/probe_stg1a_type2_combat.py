#!/usr/bin/env python3
"""Probe STG1A Type 2 collision using a live PCE source-frame state."""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_event_objects import make_system
from probe_stg1a_outer_loop import call_source_frame
from probe_stg1a_stream import STATE, SYSCARD, initialize_room, write_work

ROOT = Path(__file__).resolve().parents[1]
PLAYER_FRAME_ROUTINE = 0x42D8
PLAYER_CONTACT_ROUTINE = 0xC23C
PLAYER_CONTACT_RETURN = 0xC2A6
ACTOR_DASH_DAMAGE_ROUTINE = 0xC795
RETURN_PC = 0x7FFF
ACTOR_SLOT = 9
ACTOR_TYPE = 2


def read_u16(emu, low_address, high_address):
    return emu.read(low_address) | (emu.read(high_address) << 8)


def signed8(value):
    return value - 0x100 if value & 0x80 else value


def write_u16(emu, low_address, high_address, value):
    write_work(emu, low_address, value)
    write_work(emu, high_address, value >> 8)


def call_until(emu, entry, stops, skips=None, max_steps=20_000):
    """Run retail code with only the known sound call sites bypassed."""
    emu.cpu.pc = entry
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    skip_count = 0
    for steps in range(max_steps):
        if emu.cpu.pc in stops or emu.cpu.pc == RETURN_PC:
            return emu.cpu.pc, steps, skip_count
        if skips and emu.cpu.pc in skips:
            emu.cpu.pc = skips[emu.cpu.pc]
            skip_count += 1
            continue
        emu.cpu.step()
        emu.steps += 1
    raise RuntimeError(
        f"${entry:04X} did not reach a stop; PC=${emu.cpu.pc:04X}")


def active_type2_state(state, syscard, updates):
    emu = make_system(state, syscard)
    initialize_room(emu, 3)
    for update in range(1, updates + 1):
        emu.cpu.zp_write(0x22, 0)
        emu.cpu.zp_write(0x23, 0x20)  # held RIGHT
        write_work(emu, 0x3039, 0)
        write_work(emu, 0x303A, 0x20)
        returned, _steps, _waits = call_source_frame(
            emu, PLAYER_FRAME_ROUTINE)
        if not returned:
            raise RuntimeError(
                f"PCE frame {update} did not return (PC=${emu.cpu.pc:04X})")
    actor = actor_snapshot(emu)
    if actor["type"] != ACTOR_TYPE or not actor["active_flags"] & 0x80:
        raise RuntimeError(
            f"Type 2 not active after {updates} updates: {actor}")
    if getattr(emu.disc, "reads", ()):
        raise RuntimeError(f"source setup unexpectedly read disc sectors")
    return emu, bytes(emu.mem[0x1F0000:0x1F2000]), actor


def actor_snapshot(emu):
    i = ACTOR_SLOT
    x = read_u16(emu, 0x2870 + i, 0x2889 + i)
    y = read_u16(emu, 0x283E + i, 0x2857 + i)
    x_offset = signed8(emu.read(0x2631 + i))
    y_offset = signed8(emu.read(0x2618 + i))
    return {
        "slot": i,
        "type": emu.read(0x29CE + i),
        "state": emu.read(0x26E0 + i),
        "animation": emu.read(0x243D + i),
        "frame": emu.read(0x246F + i),
        "active_flags": emu.read(0x23D9 + i),
        "class_flags": emu.read(0x23F2 + i),
        "position_raw_12_4": [x, y],
        "collision_center_raw_12_4": [x + x_offset * 16,
                                       y + y_offset * 16],
        "collision_offsets_px": [x_offset, y_offset],
        "collision_radii_px": [emu.read(0x2663 + i),
                               emu.read(0x264A + i)],
        "contact_damage": emu.read(0x272B + i),
        "hp": (emu.read(0x2712 + i) << 8) | emu.read(0x26F9 + i),
        "hit_timer": emu.read(0x24EC + i),
        "velocity_raw": [emu.read(0x24BA + i), emu.read(0x24A1 + i)],
    }


def restore_live_state(static_state, syscard, live_ram):
    emu = make_system(static_state, syscard)
    emu.mem[0x1F0000:0x1F2000] = live_ram
    return emu


def state_snapshot(emu):
    actor = actor_snapshot(emu)
    player_x = read_u16(emu, 0x2568, 0x2581)
    player_y = read_u16(emu, 0x2536, 0x254F)
    return {
        "player_position_raw_12_4": [player_x, player_y],
        "player_hp": emu.read(0x238D),
        "player_damage_timer": emu.read(0x24EB),
        "player_dash_timer": emu.read(0x2398),
        "player_flags_26": emu.cpu.zp_read(0x26),
        "room_control_flags_21": emu.cpu.zp_read(0x21),
        "actor": actor,
    }


def run_contact_case(static_state, syscard, live_ram, actor, mode,
                     offset_x=0, offset_y=0, actor_hp=None):
    emu = restore_live_state(static_state, syscard, live_ram)
    center_x, center_y = actor["collision_center_raw_12_4"]
    emu.cpu.zp_write(0x21, emu.cpu.zp_read(0x21) & ~0x0C)
    emu.cpu.zp_write(0x26, emu.cpu.zp_read(0x26) & ~0x50)
    write_work(emu, 0x24EB, 0)
    write_work(emu, 0x238D, 24)
    write_work(emu, 0x2398, 1 if mode == "dash" else 0)
    if actor_hp is not None:
        write_work(emu, 0x26F9 + ACTOR_SLOT, actor_hp & 0xFF)
        write_work(emu, 0x2712 + ACTOR_SLOT, actor_hp >> 8)
    # $C23C uses a 24 px player-center offset while standing and 8 px in dash.
    player_center_offset = 8 if mode == "dash" else 24
    player_x = center_x + offset_x * 16
    player_y = center_y + (player_center_offset + offset_y) * 16
    write_u16(emu, 0x2568, 0x2581, player_x)
    write_u16(emu, 0x2536, 0x254F, player_y)
    before = state_snapshot(emu)
    skips = {0xC766: 0xC76B}
    if mode == "dash":
        skips.update({0xC7D8: 0xC7DD, 0xC803: 0xC806})
    stop_pc, steps, skipped_sounds = call_until(
        emu,
        PLAYER_CONTACT_ROUTINE,
        {PLAYER_CONTACT_RETURN},
        skips=skips,
    )
    after = state_snapshot(emu)
    return {
        "name": (f"{mode}-dx{offset_x:+d}-dy{offset_y:+d}"),
        "mode": mode,
        "offset_from_source_actor_center_px": [offset_x, offset_y],
        "diagnostic_overrides": {
            "cleared_global_collision_gate_mask_21": "$0C",
            "cleared_player_flags_mask_26": "$50",
            "player_hp_reset": 24,
            "actor_class_flags_preserved": True,
            "actor_hp_override": actor_hp,
        },
        "routine": "$C23C",
        "stop_pc": f"${stop_pc:04X}",
        "cpu_steps": steps,
        "skipped_sound_calls": skipped_sounds,
        "before": before,
        "after": after,
        "changed": before != after,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", type=Path, default=STATE)
    ap.add_argument("--syscard", type=Path, default=SYSCARD)
    ap.add_argument("--updates", type=int, default=160)
    ap.add_argument(
        "--output", type=Path,
        default=ROOT / "build/stg1a-review-20261203/collision/type2-combat.json",
    )
    args = ap.parse_args()
    if args.updates < 141:
        ap.error("--updates must include the observed Type 2 spawn (update 141)")
    if not args.state.is_file() or not args.syscard.is_file():
        ap.error("STG1A save and System Card ROM must both be available")
    static_state = parse(decompress(str(args.state)))
    if static_state["CDRAM"][2][0xA000:0xA005] != b"STG1A":
        ap.error("input save must contain resident STG1A data")
    syscard = args.syscard.read_bytes()
    source_emu, live_ram, actor = active_type2_state(
        static_state, syscard, args.updates)

    cases = []
    # Sample the inclusive source hitbox edge and the first pixel outside it.
    for dx in (15, 16, -15, -16):
        cases.append(run_contact_case(
            static_state, syscard, live_ram, actor, "standing", offset_x=dx))
    for dy in (32, 33, -32, -33):
        cases.append(run_contact_case(
            static_state, syscard, live_ram, actor, "standing", offset_y=dy))
    cases.append(run_contact_case(
        static_state, syscard, live_ram, actor, "standing", offset_x=0,
        offset_y=0))
    cases.append(run_contact_case(
        static_state, syscard, live_ram, actor, "dash", offset_x=0,
        offset_y=0))
    cases.append(run_contact_case(
        static_state, syscard, live_ram, actor, "dash", offset_x=0,
        offset_y=0, actor_hp=20))
    for dx in (15, 16, -15, -16):
        cases.append(run_contact_case(
            static_state, syscard, live_ram, actor, "dash", offset_x=dx,
            actor_hp=20))
    for dy in (15, 16, -15, -16, 18, 19, -18, -19,
               20, 21, -20, -21, 22, 23, -22, -23,
               24, 25, -24, -25, 32, 33, -32, -33):
        cases.append(run_contact_case(
            static_state, syscard, live_ram, actor, "dash", offset_y=dy,
            actor_hp=20))

    report = {
        "source_state": str(args.state),
        "source_setup": {
            "room": 3,
            "routine": "$42D8",
            "updates": args.updates,
            "input": "held RIGHT",
            "actor": actor,
            "player_at_setup_raw_12_4": [
                read_u16(source_emu, 0x2568, 0x2581),
                read_u16(source_emu, 0x2536, 0x254F),
            ],
            "player_hp": source_emu.read(0x238D),
            "disc_reads": list(getattr(source_emu.disc, "reads", ())),
        },
        "source_routines": {
            "player_contact_and_dash_scan": "$C23C",
            "normal_contact_damage": "$C728",
            "dash_damage": "$C795",
            "dash_damage_sound_call_skipped_in_source_contact": "$C7D8",
            "contact_sound_call_skipped": "$C766",
        },
        "scope": (
            "original PCE collision routine on a RAM snapshot taken after "
            "complete source updates; each case restores the same actor frame "
            "and changes only the documented diagnostic fields"
        ),
        "cases": cases,
        "summary": {
            "case_count": len(cases),
            "player_damage_cases": sum(
                case["after"]["player_hp"] < case["before"]["player_hp"]
                for case in cases),
            "actor_hp_changed_cases": sum(
                case["after"]["actor"]["hp"] != case["before"]["actor"]["hp"]
                for case in cases),
            "actor_deactivated_cases": sum(
                bool(case["before"]["actor"]["active_flags"] & 0x80) and
                not bool(case["after"]["actor"]["active_flags"] & 0x80)
                for case in cases),
        "dash_actor_damage_cases": sum(
            case["mode"] == "dash" and
            case["after"]["actor"]["hp"] < case["before"]["actor"]["hp"]
            for case in cases),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "setup_actor": actor,
        "summary": report["summary"],
        "results": [{
            "name": case["name"],
            "player_hp": case["after"]["player_hp"],
            "actor_hp": case["after"]["actor"]["hp"],
        } for case in cases],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
