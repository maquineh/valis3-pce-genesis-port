#!/usr/bin/env python3
"""Run the STG1A event handlers and object updates in the PCE runtime.

The probe initializes the source room, invokes its original event handler,
then calls the original object dispatcher for a fixed number of updates. It
does not run the player loop or claim to model combat/collision.
"""
import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from pce_system import PCESystem
from probe_stg1a_rooms import ROOM_INDEX, STATE, SYSCARD, u16

ROOT = Path(__file__).resolve().parents[1]
RETURN_PC = 0x7FFF
ROOM_INITIALIZER = 0x42A3
ROOM_HANDLERS = {1: 0x6E46, 2: 0x6E5C}
SOURCE_SAT_INITIALIZER = 0xD4B0
EVENTS = {
    1: ({'type': 17, 'slot': 7, 'argument': 0x91, 'x': 0x87, 'y': 0x0D},),
    2: (
        {'type': 22, 'slot': 5, 'argument': 0x16, 'x': 0xA4, 'y': 0x02},
        {'type': 19, 'slot': 6, 'argument': 0x13, 'x': 0xAA, 'y': 0x02},
        {'type': 20, 'slot': 7, 'argument': 0x14, 'x': 0xAA, 'y': 0x12},
    ),
}


class NullDisc:
    def __init__(self):
        self.reads = []

    def read_sector(self, sector):
        self.reads.append(sector)
        raise RuntimeError(f'unexpected disc read: {sector}')


def call(emu, entry, max_steps=200_000):
    emu.cpu.pc = entry
    emu.cpu.sp = 0xFD
    return_value = RETURN_PC - 1
    emu.mem[0x1F0100 + 0xFE] = return_value & 0xFF
    emu.mem[0x1F0100 + 0xFF] = return_value >> 8
    for steps in range(max_steps):
        if emu.cpu.pc == RETURN_PC:
            return steps
        emu.cpu.step()
        emu.steps += 1
    raise RuntimeError(f'${entry:04X} did not return; PC=${emu.cpu.pc:04X}')


def initialize_source_sat(emu):
    """Run the PCE routine that resets the software SAT and $309A budget."""
    return call(emu, SOURCE_SAT_INITIALIZER)


def make_system(state, syscard, disc=None):
    emu = PCESystem(disc if disc is not None else NullDisc(), verbose=False)
    cdram = state['CDRAM'][2]
    emu.mem[:len(syscard)] = syscard
    emu.mem[0x100000:0x110000] = cdram
    emu.mem[0x1F0000:0x1F2000] = state['BaseRAM'][2][:0x2000]
    emu.vram[:] = state['VRAM'][2]
    for index, color in enumerate(__import__('struct').unpack(
            '<512H', state['color_table'][2])):
        emu.cram[index] = color
    emu.cpu.mpr = list(state['MPR'][2])
    emu._bios_enabled = False
    for index, name in {
        5: 'CR', 6: 'RCR', 7: 'BXR', 8: 'BYR', 9: 'MWR',
        10: 'HSR', 11: 'HDR', 12: 'VSR', 13: 'VDR', 14: 'VCR',
        15: 'DCR', 16: 'SOUR', 17: 'DESR', 18: 'LENR', 19: 'SATB',
    }.items():
        if name in state:
            emu.regs[index] = u16(state[name][2])
    emu.mawr, emu.marr = u16(state['MAWR'][2]), u16(state['MARR'][2])
    return emu


def raw_word(emu, low_address):
    return emu.read(low_address) | (emu.read(low_address + 1) << 8)


def snapshot(emu, index):
    # $2569/$2582 are the X coordinate; $2537/$2550 are Y. Both are 12.4
    # fixed-point pixel coordinates; the low nibble is the fractional pixel.
    x = (emu.read(0x2582 + index) << 8) | emu.read(0x2569 + index)
    y = (emu.read(0x2550 + index) << 8) | emu.read(0x2537 + index)
    velocity_y_q4 = emu.read(0x24A1 + index)
    velocity_x_q4 = emu.read(0x24BA + index)
    return {
        'x_12_4_raw': x,
        'x_pixels': x / 16,
        'y_12_4_raw': y,
        'y_pixels': y / 16,
        'step_24A1_raw': emu.read(0x24A1 + index),
        'step_24BA_raw': emu.read(0x24BA + index),
        'velocity_y_q4_raw': velocity_y_q4,
        'velocity_y_q4_signed': (velocity_y_q4 - 0x100
                                 if velocity_y_q4 & 0x80
                                 else velocity_y_q4),
        'velocity_x_q4_raw': velocity_x_q4,
        'velocity_x_q4_signed': (velocity_x_q4 - 0x100
                                 if velocity_x_q4 & 0x80
                                 else velocity_x_q4),
        'animation_id': emu.read(0x243D + index),
        'current_frame': emu.read(0x246F + index),
        'class_flags': emu.read(0x23F2 + index),
        'state_byte': emu.read(0x26E0 + index),
        'object_type': emu.read(0x29CE + index),
    }


def run_room(state, syscard, room, update_count):
    emu = make_system(state, syscard)
    emu.mem[0x1F0000 + (ROOM_INDEX - 0x2000)] = room
    init_steps = call(emu, ROOM_INITIALIZER)
    handler = ROOM_HANDLERS[room]
    handler_steps = call(emu, handler)
    camera_x = raw_word(emu, 0x29E6)
    camera_y = raw_word(emu, 0x29E8)
    byx, byy = emu.regs[7], emu.regs[8]
    objects = []
    for event in EVENTS[room]:
        index = 16 + event['slot']
        template = state['CDRAM'][2][0xA09C + event['type'] * 19:
                                    0xA09C + (event['type'] + 1) * 19]
        state_byte = template[1]
        table_offset = 0x401C + state_byte * 2
        state_handler = int.from_bytes(
            state['CDRAM'][2][table_offset:table_offset + 2], 'little')
        objects.append({
            'event': {**event, 'handler': f'${handler:04X}',
                      'spawn_handler': '$5729', 'object_array_index': index,
                      'state_dispatch_handler': f'${state_handler:04X}'},
            'trajectory': [snapshot(emu, index)],
        })

    update_steps = []
    for _ in range(update_count):
        update_steps.append(call(emu, 0x584D))
        for obj in objects:
            obj['trajectory'].append(
                snapshot(emu, obj['event']['object_array_index']))

    if emu.disc.reads:
        raise RuntimeError(f'room {room} unexpectedly read disc sectors')
    return {
        'room': room,
        'room_initializer': f'${ROOM_INITIALIZER:04X}',
        'room_initializer_cpu_steps': init_steps,
        'event_handler': f'${handler:04X}',
        'event_handler_cpu_steps': handler_steps,
        'camera_x_12_4_raw': camera_x,
        'camera_x_pixels': camera_x / 16,
        'camera_y_12_4_raw': camera_y,
        'camera_y_pixels': camera_y / 16,
        'vdc_scroll_x': byx,
        'vdc_scroll_y': byy,
        'update_entry': '$584D',
        'updates': update_count,
        'cpu_steps_per_update': update_steps,
        'objects': objects,
        'disc_reads': emu.disc.reads,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--syscard', type=Path, default=SYSCARD)
    parser.add_argument('--updates', type=int, default=16)
    parser.add_argument('--output', type=Path,
                        default=ROOT / 'build/stg1a-review-20261203/event-objects/object-runtime.json')
    args = parser.parse_args()
    state = parse(decompress(str(args.state)))
    if state['CDRAM'][2][0xA000:0xA005] != b'STG1A':
        raise ValueError('expected an STG1A state')
    if not args.syscard.is_file():
        parser.error(f'System Card ROM not found: {args.syscard}')
    syscard = args.syscard.read_bytes()

    rooms = [run_room(state, syscard, room, args.updates)
             for room in sorted(EVENTS)]
    report = {
        'state': str(args.state),
        'coordinate_format': 'PCE world coordinates are 12.4 fixed-point pixels; X is $2569/$2582, Y is $2537/$2550. Event handlers pass X in $D6 and Y in $D7; $5729 stores those axes into the arrays above.',
        'camera_format': 'camera X is $29E6/$29E7; camera Y is $29E8/$29E9; both use 12.4 fixed-point pixels.',
        'rooms': rooms,
        'scope': 'source room initializer, source room event handler, and isolated $584D object updates; no player loop, render scheduling, combat, damage or collision',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for room in rooms:
        for obj in room['objects']:
            start, end = obj['trajectory'][0], obj['trajectory'][-1]
            print(f"room {room['room']} type {obj['event']['type']}: "
                  f"x {start['x_pixels']:.2f}->{end['x_pixels']:.2f}px; "
                  f"y {start['y_pixels']:.2f}->{end['y_pixels']:.2f}px; "
                  f"frame {start['current_frame']:02X}->{end['current_frame']:02X}")
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
