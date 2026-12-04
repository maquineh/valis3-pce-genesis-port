#!/usr/bin/env python3
"""Trace complete STG1A outer-loop frames from the static PCE save."""
import argparse
import json
import struct
from pathlib import Path

from pce_gfx import vce_word_to_rgb
from pce_state import decompress, parse
from probe_stg1a_action_loop import render_frame, snapshot
from probe_stg1a_event_objects import initialize_source_sat, make_system
from probe_stg1a_stream import (
    ROOM_INDEX, STATE, SYSCARD, camera_position,
    initialize_room, player_position, write_work,
)

ROOT = Path(__file__).resolve().parents[1]
OUTER_FRAME_ROUTINE = 0x42D8
OUTER_FRAME_MAX_STEPS = 1_000_000
RETURN_PC = 0x7FFF
VSYNC_WAIT_PC = 0xE3C4


def parse_press_events(value):
    events = {}
    for event in value.split(","):
        update, mask = event.split(":", 1)
        events[int(update, 0)] = int(mask, 0)
    return events


def call_source_frame(emu, entry, max_steps=OUTER_FRAME_MAX_STEPS,
                     stop_on_disc_read=False):
    """Run one source frame through its VSync wait and synthetic return.

    The lightweight PCE harness does not generate VBlank IRQs on its own.
    The retail wait compares A with the frame counter at $2241, so advancing
    that byte at $E3C4 releases the same wait and lets the source routine RTS.
    The source routine at $D4B0 resets the software SAT pointer/page and its
    $309A 64-sprite budget. The harness enters below that initialization, so
    it runs the PCE routine before each complete $42D8 frame.
    """
    if entry == OUTER_FRAME_ROUTINE:
        initialize_source_sat(emu)
    emu.cpu.pc = entry
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    vblank_waits = 0
    initial_disc_reads = len(getattr(emu.disc, "reads", ()))
    for steps in range(max_steps):
        if emu.cpu.pc == RETURN_PC:
            return True, steps, vblank_waits
        if emu.cpu.pc == VSYNC_WAIT_PC:
            write_work(emu, 0x2241, (emu.read(0x2241) + 1) & 0xFF)
            vblank_waits += 1
        emu.cpu.step()
        emu.steps += 1
        if (stop_on_disc_read and
                len(getattr(emu.disc, "reads", ())) > initial_disc_reads):
            return False, steps + 1, vblank_waits
    raise RuntimeError(f"${entry:04X} did not return; PC=${emu.cpu.pc:04X}")


def attach_runtime_state(emu, trace):
    event_objects = []
    for index in (22, 23):
        event_objects.append({
            'object_array_index': index,
            'type': emu.read(0x29CE + index),
            'state': emu.read(0x26E0 + index),
            'animation': emu.read(0x243D + index),
            'frame': emu.read(0x246F + index),
            'class_flags': emu.read(0x23F2 + index),
            'x_12_4_raw': (emu.read(0x2582 + index) << 8) |
                          emu.read(0x2569 + index),
            'y_12_4_raw': (emu.read(0x2550 + index) << 8) |
                          emu.read(0x2537 + index),
        })
    trace["runtime_state"] = {
        "room_index_2379": emu.read(0x2379),
        "player_mode_2378": emu.read(0x2378),
        "room_handler_flags_20": emu.cpu.zp_read(0x20),
        "room_handler_flags_21": emu.cpu.zp_read(0x21),
        "script_dispatch_index_3044": emu.read(0x3044),
        "script_state_3049": emu.read(0x3049),
        "script_counter_303d": emu.read(0x303D),
        "script_counter_303e": emu.read(0x303E),
        "frame_counter_2362": emu.read(0x2362),
        "compare_value_2566": emu.read(0x2566),
        "compare_value_2567": emu.read(0x2567),
        "sat_entries": trace.get("source_sat_entries"),
        "event_objects_22_23": event_objects,
    }
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--syscard", type=Path, default=SYSCARD)
    parser.add_argument(
        "--retail-dir", type=Path,
        help="folder containing the original Valis III Track NN.bin files",
    )
    parser.add_argument("--room", type=int, choices=(0, 1, 2, 3), default=0)
    parser.add_argument("--updates", type=int, default=30)
    parser.add_argument("--max-steps-per-frame", type=int,
                        default=OUTER_FRAME_MAX_STEPS)
    parser.add_argument("--stop-on-disc-read", action="store_true",
                        help="stop at the first real CD sector request")
    parser.add_argument("--press", type=lambda value: int(value, 0), default=0)
    parser.add_argument(
        "--press-events", type=parse_press_events,
        help="one-update press masks as update:mask pairs, e.g. 1:0x02,45:0x08; overrides --press",
    )
    parser.add_argument("--hold", type=lambda value: int(value, 0), default=0)
    parser.add_argument(
        "--hold-events", type=parse_press_events,
        help="held input masks as update:mask pairs; each mask persists until the next event",
    )
    parser.add_argument(
        "--clear-zp21-bit2", action="store_true",
        help="diagnostic override: clear the source player-control gate before the loop",
    )
    parser.add_argument("--render-dir", type=Path,
                        help="save source-rendered PCE frames as PNG")
    parser.add_argument("--background-only", action="store_true",
                        help="omit SAT sprites from rendered frames")
    parser.add_argument(
        "--render-selected-updates",
        type=lambda value: {int(item, 0) for item in value.split(",")},
        help="when rendering, capture only this comma-separated update list",
    )
    parser.add_argument(
        "--vram-snapshot-dir", type=Path,
        help="save raw source VRAM and CRAM at the selected updates",
    )
    parser.add_argument(
        "--ram-snapshot-dir", type=Path,
        help="save source work RAM at the selected updates",
    )
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "build/stg1a-review-20261203/outer-loop/room0-neutral.json",
    )
    args = parser.parse_args()
    if args.updates < 1 or args.max_steps_per_frame < 1:
        parser.error("--updates and --max-steps-per-frame must be positive")
    if (args.hold_events and any(
            update < 1 or update > args.updates
            for update in args.hold_events)):
        parser.error("--hold-events updates must be within the requested replay")
    if ((args.vram_snapshot_dir or args.ram_snapshot_dir) and
            not args.render_selected_updates):
        parser.error("RAM/VRAM snapshots require --render-selected-updates")
    if not args.state.is_file() or not args.syscard.is_file():
        parser.error("STG1A state and System Card ROM must both be available")

    state = parse(decompress(str(args.state)))
    cdram = state["CDRAM"][2]
    if cdram[0xA000:0xA005] != b"STG1A":
        parser.error("input state must contain resident STG1A data")
    colors = [vce_word_to_rgb(word) for (word,) in struct.iter_unpack(
        "<H", cdram[0xA264:0xA864])]
    disc = None
    if args.retail_dir:
        from valis_disc import ValisDisc
        disc = ValisDisc(retail=args.retail_dir)
    emu = make_system(state, args.syscard.read_bytes(), disc=disc)
    initializer_steps = initialize_room(emu, args.room)

    zp21_before_override = emu.cpu.zp_read(0x21)
    if args.clear_zp21_bit2:
        emu.cpu.zp_write(0x21, zp21_before_override & ~0x04)
    zp21_at_loop_start = emu.cpu.zp_read(0x21)

    traces = [attach_runtime_state(emu, snapshot(emu, 0, 0, 0))]
    if args.ram_snapshot_dir:
        args.ram_snapshot_dir.mkdir(parents=True, exist_ok=True)
        (args.ram_snapshot_dir / "frame_0000.wram.bin").write_bytes(
            bytes(emu.mem[0x1F0000:0x1F2000]))
    total_cpu_steps = 0
    transition = None
    hold_events = sorted((args.hold_events or {}).items())
    hold_event_index = 0
    active_hold = args.hold
    for frame in range(1, args.updates + 1):
        # call_source_frame runs the retail $D4B0 SAT initializer before the
        # complete $42D8 wrapper fills the list.
        hit = (args.press_events.get(frame, 0)
               if args.press_events is not None else
               args.press if frame == 1 else 0)
        while (hold_event_index < len(hold_events) and
               hold_events[hold_event_index][0] <= frame):
            active_hold = hold_events[hold_event_index][1]
            hold_event_index += 1
        hold = active_hold
        emu.cpu.zp_write(0x22, hit)
        emu.cpu.zp_write(0x23, hold)
        write_work(emu, 0x3039, hit)
        write_work(emu, 0x303A, hold)

        returned, steps, vblank_waits = call_source_frame(
            emu, OUTER_FRAME_ROUTINE, max_steps=args.max_steps_per_frame,
            stop_on_disc_read=args.stop_on_disc_read)
        total_cpu_steps += steps
        traces.append(attach_runtime_state(
            emu, snapshot(emu, frame, hit, hold)))
        traces[-1]["vdc_scroll_x"] = emu.regs[7] & 0x01FF
        traces[-1]["vdc_scroll_y"] = emu.regs[8] & 0x01FF
        traces[-1]["zero_page_20"] = emu.cpu.zp_read(0x20)
        traces[-1]["zero_page_21"] = emu.cpu.zp_read(0x21)
        traces[-1]["source_cpu_steps"] = steps
        traces[-1]["source_frame_returned"] = returned
        traces[-1]["synthetic_vblank_waits"] = vblank_waits
        if args.render_dir and (
                args.render_selected_updates is None or
                frame in args.render_selected_updates):
            output = args.render_dir / f"frame_{frame:04d}.png"
            render_frame(emu, colors, output,
                         include_sprites=not args.background_only)
        if args.vram_snapshot_dir and frame in args.render_selected_updates:
            args.vram_snapshot_dir.mkdir(parents=True, exist_ok=True)
            (args.vram_snapshot_dir / f"frame_{frame:04d}.vram").write_bytes(
                bytes(emu.vram))
            cram = b"".join((word & 0xFFFF).to_bytes(2, "little")
                            for word in emu.cram)
            (args.vram_snapshot_dir / f"frame_{frame:04d}.cram").write_bytes(cram)
        if args.ram_snapshot_dir and frame in args.render_selected_updates:
            (args.ram_snapshot_dir / f"frame_{frame:04d}.wram.bin").write_bytes(
                bytes(emu.mem[0x1F0000:0x1F2000]))
        if not returned:
            disc_reads = getattr(emu.disc, "reads", ())
            transition = {
                "source_update": frame,
                "source_routine": f"${OUTER_FRAME_ROUTINE:04X}",
                "pc": f"${emu.cpu.pc:04X}",
                "room": emu.read(ROOM_INDEX),
                "reason": "first_cd_sector_read" if args.stop_on_disc_read else "frame_not_returned",
                "disc_reads": list(disc_reads[-40:]),
            }
            break

    report = {
        "source_state": str(args.state),
        "room_after_initializer": args.room,
        "initializer": "$42A3",
        "initializer_cpu_steps": initializer_steps,
        "outer_frame_routine": f"${OUTER_FRAME_ROUTINE:04X}",
        "source_frame_max_cpu_steps": args.max_steps_per_frame,
        "max_steps_per_frame": args.max_steps_per_frame,
        "stop_on_disc_read": args.stop_on_disc_read,
        "requested_updates": args.updates,
        "completed_updates": len(traces) - 1,
        "input": {
            "new_press_buffer_22": args.press,
            "new_press_events": (
                {str(frame): mask for frame, mask in
                 sorted(args.press_events.items())}
                if args.press_events is not None else
                ({"1": args.press} if args.press else {})
            ),
            "held_buffer_23": args.hold,
            "held_input_events": (
                {str(frame): mask for frame, mask in
                 sorted(args.hold_events.items())}
                if args.hold_events is not None else {}
            ),
            "press_duration_source_updates": 1,
        },
        "rendered_selected_updates": (
            sorted(args.render_selected_updates)
            if args.render_selected_updates is not None else None
        ),
        "render_content": "background only" if args.background_only else
                          "background and source SAT sprites",
        "vram_snapshot_updates": (
            sorted(args.render_selected_updates)
            if args.vram_snapshot_dir else None
        ),
        "wram_snapshot_updates": (
            sorted(args.render_selected_updates)
            if args.ram_snapshot_dir else None
        ),
        "zero_page_21_after_initializer": zp21_before_override,
        "cleared_zp21_bit2_for_diagnostic": args.clear_zp21_bit2,
        "zero_page_21_at_start_of_loop": zp21_at_loop_start,
        "total_cpu_steps": total_cpu_steps,
        "disc_source": str(args.retail_dir) if args.retail_dir else "null disc",
        "disc_sector_read_count": len(getattr(emu.disc, "reads", ())),
        "disc_sector_reads_first_64": list(
            getattr(emu.disc, "reads", ())[:64]
        ),
        "synthetic_vblank_counter_increments": sum(
            trace.get("synthetic_vblank_waits", 0) for trace in traces
        ),
        "transition": transition,
        "traces": traces,
        "scope": (
            "one complete $42D8 source frame per update, releasing the retail "
            "$E3C4 VSync wait by incrementing $2241 in the probe; inputs are "
            "synthetic, starting from a static Mednafen state"
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items()
                      if key != "traces"}, indent=2))


if __name__ == "__main__":
    main()
