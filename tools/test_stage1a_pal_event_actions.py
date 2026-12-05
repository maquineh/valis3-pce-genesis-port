"""Verify that A/C leave scripted STG1A actors on their source paths in PAL."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import BRAM, STG1A, latest_checkpoint, run
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    build = args.artifacts / 'build'
    kernel = symbols(build, 'ipx')
    locals_ = symbols(build, 'stage1a')
    listing = (build / 'stage1a.mmd.elf.sym').read_text()
    events = int(re.search(r'^([0-9a-fA-F]+) [dD] stage1a_events$', listing, re.M)[1], 16) & 65535
    wave = locals_['stage1a_wave']
    fixture = args.bram.read_bytes()
    offset = latest_checkpoint(fixture)
    end = offset + checkpoint_crc_offset(3)
    report = {}
    for room, x, y, frames, pulses in (
        (1, 32, 208, (2390, 2420, 2450, 2475, 2510, 2550, 2568, 2585, 2610),
         (2400, 2430, 2460, 2485, 2520, 2560, 2580, 2600)),
        (2, 160, 64, (2390, 2440, 2510, 2600, 2700, 2800, 2900, 3000, 3080),
         (2400, 2490, 2590, 2690, 2790, 2890, 2990, 3070)),
    ):
        bram = bytearray(fixture)
        struct.pack_into('>BBHH', bram, offset + 4, STG1A, 1, 0x8000 | (room << 11) | x, y)
        struct.pack_into('>H', bram, end, crc16_ccitt(bram[offset:end]))
        runs = {}
        for mode in ('control', 'action'):
            name = f'area-{room + 1}-{mode}'
            save = args.output / f'{name}-save'
            save.mkdir()
            (save / BRAM).write_bytes(bram)
            inputs = ['2230:down:4', '2270:start:4']
            if mode == 'action':
                inputs += [f'{frame}:{"a" if i % 2 == 0 else "y"}:4' for i, frame in enumerate(pulses)]
            observe = tuple(sorted(set(frames + tuple(frame + 3 for frame in pulses))))
            samples = run(args, name, save, inputs, observe, frames)
            shots = []
            for frame, ram in samples.items():
                assert ram[kernel['next_module'] ^ 1] == STG1A
                assert not ram[(wave + 5) ^ 1], f'weapon launched in scripted area {room + 1}'
                payload = ram[events:events + 5 * 22]
                assert [payload[(i * 22 + 1) ^ 1] for i in range(5)] == [17, 16, 22, 19, 20]
                tick_name = 'stage1a_room1_event_tick' if room == 1 else 'stage1a_room2_script_tick'
                tick_address = locals_[tick_name]
                tick = ram[tick_address ^ 1] if room == 1 else struct.unpack_from('<H', ram, tick_address)[0]
                shot = {'frame': frame, 'event_tick': tick, 'event_state_sha256': sha256(payload).hexdigest(),
                        'player_hp': ram[kernel['campaign_items'] ^ 1]}
                if frame in frames:
                    image = args.output / name / f'frame_{frame:04d}.png'
                    shot['frame_sha256'] = sha256(image.read_bytes()).hexdigest()
                shots.append(shot)
            runs[mode] = shots
        assert runs['control'] == runs['action'], (room, runs)
        matched = runs['action']
        assert len({sample['event_tick'] for sample in matched}) > 1
        assert len({sample['frame_sha256'] for sample in matched if 'frame_sha256' in sample}) > 1
        report[room + 1] = {'actor_types': [16, 17] if room == 1 else [19, 20, 22],
                            'input_pulses': list(pulses), 'matched_control': matched}
        print(f'PASS: PAL area {room + 1}, {len(frames)} identical rendered frames with and without A/C')
    (args.output / 'pal-event-actions.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
