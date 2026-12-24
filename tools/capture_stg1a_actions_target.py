#!/usr/bin/env python3
"""Replay a native PCE action script on the isolated NTSC campaign fixture."""
import argparse
import ctypes as ct
import hashlib
import json
import struct
import sys
from pathlib import Path

import test_megacd_libretro as harness
from pce_input_oracle import BUTTONS, mask_changes
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt

# The GX core maps libretro Y to MD A, B to MD B, and A to MD C.
TARGET_BUTTONS = {'I': 'b', 'II': 'a', 'run': 'start', 'up': 'up',
                  'down': 'down', 'left': 'left', 'right': 'right'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'source', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--route-start', type=int, default=2530)
    args = parser.parse_args()
    source = json.loads((args.source / 'trace.json').read_text())
    count = source['frames'][-1]['frame']
    changes = mask_changes(source['input'])
    assert all(not mask & ~sum(BUTTONS[k] for k in TARGET_BUTTONS) for mask in changes.values())
    events = ['600:start:4', '2230:down:4', '2270:start:4']
    boundaries = sorted(changes) + [count + 1]
    for first, end in zip(boundaries, boundaries[1:]):
        for name, target in TARGET_BUTTONS.items():
            if changes[first] & BUTTONS[name]:
                events.append(f'{args.route_start + first - 1}:{target}:{end - first}')

    args.output.mkdir(parents=True, exist_ok=False)
    save = args.output / 'save'
    save.mkdir()
    fixture = bytearray(args.bram.read_bytes())
    offset = latest_checkpoint(fixture)
    struct.pack_into('>BBHH', fixture, offset + 4, 11, 1, 0x9820, 208)
    fixture[offset + 12:offset + 18] = bytes((24, 0, 1, 0, 255, 3))
    fixture[offset + 18:offset + 60] = bytes(42)
    struct.pack_into('>H', fixture, offset + 18 + 11 * 2, 4)
    end = offset + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, end, crc16_ccitt(fixture[offset:end]))
    (save / 'scd_U.brm').write_bytes(fixture)
    kernel = symbols(args.artifacts / 'build', 'ipx')
    stage = symbols(args.artifacts / 'build', 'stage1a')
    rows, loaded = [], {}

    def before(core, frame):
        loaded['core'] = core

    def after(frame, video):
        update = frame - args.route_start + 1
        if not 0 <= update <= count + 1:
            return
        core = loaded['core']
        ram = ct.string_at(core.retro_get_memory_data(2), 65536)
        byte = lambda address: ram[address ^ 1]
        wave = stage['stage1a_wave']
        row = {'frame': frame, 'source_update': update,
               'scene': byte(kernel['next_module']), 'hp': byte(kernel['campaign_items']),
               'hurt_timer': byte(stage['stage1a_type2'] + 11),
               'wave': {'x': struct.unpack_from('<h', ram, wave)[0],
                        'y': struct.unpack_from('<h', ram, wave + 2)[0],
                        'dx': struct.unpack('b', bytes([byte(wave + 4)]))[0],
                        'ticks': byte(wave + 5), 'damage': byte(wave + 6)}}
        for name in ('stage1a_room3_visual_phase', 'stage1a_room3_player_hidden'):
            row[name] = byte(stage[name])
        size = core.retro_serialize_size()
        state = ct.create_string_buffer(size)
        assert core.retro_serialize(state, size)
        raw = state.raw
        row['state_sha256'] = hashlib.sha256(raw).hexdigest()
        (args.output / f'state_{frame:04d}.bin').write_bytes(raw)
        harness.write_png(args.output / f'frame_{frame:04d}.png', video)
        rows.append(row)

    sys.argv = [sys.argv[0], '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--save-dir', str(save),
                '--frames', str(args.route_start + count + 1), '--script-only', '--expect-video', 'ntsc']
    for event in events:
        sys.argv += ['--event', event]
    harness.main(before_frame=before, after_frame=after)
    report = {'input': source['input'], 'source': str(args.source),
              'source_state_sha256': source['source_state_sha256'],
              'route_start': args.route_start, 'route': events,
              'fixture': 'CONTINUE area 4, x=32 y=208, pickup already collected',
              'core_sha256': hashlib.sha256(args.core.read_bytes()).hexdigest(),
              'cue': str(args.cue), 'frames': rows}
    (args.output / 'trace.json').write_text(json.dumps(report, indent=2) + '\n')
    assert len(rows) == count + 2 and all(r['scene'] == 11 and r['hp'] == 24 for r in rows)
    print(f'Captured {count} action updates with RAM, SAT and video; see trace.json')


if __name__ == '__main__':
    main()
