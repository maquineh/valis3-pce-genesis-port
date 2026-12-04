#!/usr/bin/env python3
"""Run STG1A event-object animation IDs through the original PCE stepper.

This is a narrow source-runtime probe. It executes the game's animation select
routine at $67F7 and per-update routine at $67DD against the supplied STG1A
CDRAM; it does not simulate object movement, AI, collision or global frame time.
"""
import argparse
from itertools import cycle, islice
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from pce_state import decompress, parse
from extract_stg1a_event_objects import EXTRA_ANIMATIONS
from pce_system import PCESystem
from render_pce_state import word

STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
ANIM_TABLE = 0xA744
OBJECT_TYPES = (17, 16, 22, 19, 20)
RECORD_BASE = 0xA09C
RECORD_SIZE = 19


class NullDisc:
    def read_sector(self, sector):
        raise RuntimeError(f'unexpected disc read: {sector}')


def sequence(cdram, animation):
    pointer = word(cdram, ANIM_TABLE + animation * 2)
    count = cdram[pointer]
    return pointer, [(cdram[pointer + i * 2], cdram[pointer + i * 2 - 1])
                     for i in range(count, 0, -1)]


def run_animation(cdram, animation, updates):
    emu = PCESystem(NullDisc(), verbose=False)
    emu.mem[0x100000:0x110000] = cdram
    emu.cpu.mpr = [0xFF, 0xF8, 0x80, 0x81, 0x82, 0x85, 0x83, 0x00]
    # The source animation routine uses these small RAM fields as its current
    # animation ID, timer and update lock. Start from a clean object slot 0.
    for address, value in ((0x2AAF, 0x10), (0x2C14, 0), (0x2CAD, 0)):
        emu.write(address, value)

    def call(entry):
        emu.cpu.pc = entry
        for _ in range(500):
            if emu.cpu.pc in (0x67F6, 0x681C):
                return
            emu.cpu.step()
        raise RuntimeError(f'animation {animation:02X} did not return from ${entry:04X}')

    emu.cpu.x = 0
    emu.cpu.a = animation
    call(0x67F7)
    frames = [emu.read(0x2C7A)]
    delays = [emu.read(0x2CAD)]
    for _ in range(updates - 1):
        call(0x67DD)
        frames.append(emu.read(0x2C7A))
        delays.append(emu.read(0x2CAD))
    return frames, delays


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state', type=Path, default=STATE)
    ap.add_argument('--updates', type=int, default=24)
    ap.add_argument('--output', type=Path,
                    default=ROOT / 'build/stg1a-review-20261203/event-objects/animation-runtime.json')
    args = ap.parse_args()
    parsed = parse(decompress(str(args.state)))
    cdram = parsed['CDRAM'][2]
    if cdram[0xA000:0xA005] != b'STG1A':
        raise ValueError('expected an STG1A state')

    objects = []
    for object_type in OBJECT_TYPES:
        record = cdram[RECORD_BASE + object_type * RECORD_SIZE:
                       RECORD_BASE + (object_type + 1) * RECORD_SIZE]
        object_class, state_byte, initial_animation, palette = record[:4]
        for animation in (initial_animation,
                          *EXTRA_ANIMATIONS.get(object_type, ())):
            pointer, table_sequence = sequence(cdram, animation)
            table_frames = [frame for frame, duration in table_sequence
                            for _ in range(duration)]
            expected = list(islice(cycle(table_frames), args.updates))
            frames, delays = run_animation(cdram, animation, args.updates)
            if frames != expected:
                raise AssertionError(
                    f'type {object_type} animation {animation:02X}: '
                    f'source stepper {frames!r} != table expansion {expected!r}')
            objects.append({
                'object_type': object_type,
                'class_id': object_class,
                'initial_state_byte': state_byte,
                'initial_animation_id': initial_animation,
                'animation_id': animation,
                'palette_id': palette,
                'animation_pointer': f'{pointer:04X}',
                'table_frame_duration': [
                    {'frame': frame, 'duration_updates': duration}
                    for frame, duration in table_sequence],
                'runtime_frames': frames,
                'runtime_timers': delays,
                'source_stepper_matches_table': True,
            })
    report = {
        'state': str(args.state),
        'entrypoints': {'select_animation': '$67F7', 'update_animation': '$67DD'},
        'updates_sampled': args.updates,
        'disc_reads': 0,
        'objects': objects,
        'scope': 'animation selection and frame timing only; not movement, AI, collision, damage or complete game timing',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for item in objects:
        seq = ', '.join(f"{frame['frame']:02X}x{frame['duration_updates']}"
                        for frame in item['table_frame_duration'])
        print(f"type {item['object_type']}: animation ${item['animation_id']:02X} {seq}; source stepper matches")
    print(f'Wrote {args.output}')


if __name__ == '__main__':
    main()
