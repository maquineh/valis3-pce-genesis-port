"""Check the STG1A area 4 exit and cold Continue on the European Mega CD."""

import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys

from test_campaign_pickups import STATS, symbols
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt, save_records


HARNESS = Path(__file__).with_name('test_megacd_libretro.py')
BRAM = 'scd_E.brm'
STG1A, STG2A = 11, 3
DEFAULTS = dict(zip(STATS, (24, 0, 1, 0, 255, 3)), collected=[0] * 21)


def latest_checkpoint(data):
    records = [offset for offset, version in save_records(data) if version == 3]
    assert records, 'no valid v3 checkpoint in European BRAM'
    newest = records[0]
    for offset in records[1:]:
        current = struct.unpack_from('>H', data, newest + 10)[0]
        candidate = struct.unpack_from('>H', data, offset + 10)[0]
        if 0 < (candidate - current) % 65536 < 32768:
            newest = offset
    return newest


def decode_checkpoint(data):
    offset = latest_checkpoint(data)
    scene, positioned, x, y, sequence = struct.unpack_from('>BBHHH', data, offset + 4)
    assert positioned
    inventory = dict(zip(STATS, data[offset + 12:offset + 18]),
                     collected=list(struct.unpack_from('>21H', data, offset + 18)))
    return {'scene': scene, 'position': [x, y], **inventory}, sequence


def run(args, name, save, events, ram_frames, image_frames=()):
    out = args.output / name
    command = [sys.executable, str(HARNESS), '--core', str(args.core), '--system', str(args.system),
               '--cue', str(args.cue), '--output', str(out), '--save-dir', str(save),
               '--expect-video', 'pal', '--script-only', '--no-audio-file',
               '--frames', str(max(ram_frames) + 1), '--event', '600:start:4']
    for event in events:
        command += ['--event', event]
    for frame in ram_frames:
        command += ['--capture-ram', str(frame)]
    for frame in image_frames:
        command += ['--capture', str(frame)]
    with (args.output / f'{name}.log').open('w') as log:
        result = subprocess.run(command, text=True, stdout=log, stderr=subprocess.STDOUT)
    output = (args.output / f'{name}.log').read_text()
    print(output, end='')
    result.check_returncode()
    return {frame: (out / f'ram_{frame:04d}.bin').read_bytes() for frame in ram_frames}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'upgraded-bram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    build = args.artifacts / 'build'
    kernel = symbols(build, 'ipx')
    stage1a = symbols(build, 'stage1a')
    stage2 = symbols(build, 'stage2')
    inventory = kernel['campaign_items']

    def scene(ram):
        return ram[kernel['next_module'] ^ 1]

    def snapshot(ram):
        return dict(zip(STATS, (ram[(inventory + i) ^ 1] for i in range(len(STATS)))),
                    collected=list(struct.unpack_from('<21H', ram, inventory + 6)))

    def coast(ram):
        assert scene(ram) == STG2A and ram[stage2['pickup_scene'] ^ 1] == STG2A
        return {'scene': scene(ram), 'position': list(struct.unpack_from('<HH', ram, stage2['stage_player'])),
                **snapshot(ram)}

    # Reuse a proven PAL campaign while changing only the starting location
    # in a copy of its latest BRAM record. Live RAM is read-only in both runs.
    carried = bytearray(args.upgraded_bram.read_bytes())
    previous, previous_sequence = decode_checkpoint(carried)
    assert previous['power'] == 3 and previous['speed'] == 1 and previous['lives'] == 5
    assert previous['magic'] == 9 and previous['collected'][STG1A] == 0
    offset = latest_checkpoint(carried)
    struct.pack_into('>BBHH', carried, offset + 4, STG1A, 1, 0x8000 | (3 << 11) | 32, 208)
    crc = offset + checkpoint_crc_offset(3)
    struct.pack_into('>H', carried, crc, crc16_ccitt(carried[offset:crc]))
    seeded_bram = args.output / 'carried-save'
    seeded_bram.mkdir()
    (seeded_bram / BRAM).write_bytes(carried)

    menu = [f'{2100 + 16 * i}:right:4' for i in range(9)]
    fresh_bram = args.output / 'fresh-save'
    fresh = run(args, 'full-route', fresh_bram,
                [*menu, '2350:start:4', '2520:right:1500', '2555:a:4'],
                (2499, 2557, 2600, 3860, 3930, 4050, 4150), (3930, 4050))
    assert scene(fresh[2499]) == STG1A and snapshot(fresh[2499]) == DEFAULTS
    assert fresh[2557][stage1a['drop_ticks'] ^ 1] > 0, 'area 1 crate did not open'
    first_items = snapshot(fresh[2600])
    assert first_items['power'] == 2 and first_items['mana'] == 8 and first_items['collected'][STG1A] == 3
    assert struct.unpack_from('<H', fresh[3860], stage1a['stage1a_room2_script_tick'])[0] < 1027
    assert struct.unpack_from('<H', fresh[3930], stage1a['stage1a_room2_script_tick'])[0] == 1027
    assert snapshot(fresh[3930])['magic'] == 7 and snapshot(fresh[3930])['collected'][STG1A] == 7

    continue_buttons = ['2230:down:4', '2270:start:4']
    reused = run(args, 'area4-with-upgrades', seeded_bram, [*continue_buttons, '2480:right:120'],
                 (2390, 2535, 2630, 2770), (2535, 2630))
    seed_state = {key: previous[key] for key in DEFAULTS}
    assert scene(reused[2390]) == STG1A and snapshot(reused[2390]) == seed_state

    report = {}
    for name, save, before, arrived, sequence in (
        ('full-route', fresh_bram, fresh[4050], fresh[4150], 2),
        ('area4-with-upgrades', seeded_bram, reused[2630], reused[2770], (previous_sequence + 1) % 65536),
    ):
        assert scene(before) == STG1A
        departure = snapshot(before)
        expected = {'scene': STG2A, 'position': [32, 160], **departure}
        assert coast(arrived) == expected, coast(arrived)
        saved = (save / BRAM).read_bytes()
        assert decode_checkpoint(saved) == (expected, sequence)
        restarted = run(args, f'{name}-reboot', save, continue_buttons, (2200, 2390), (2200,))
        assert snapshot(restarted[2200]) == DEFAULTS, 'cold boot carried live RAM'
        resumed = coast(restarted[2390])
        assert resumed == expected, resumed
        assert (save / BRAM).read_bytes()[16:] == saved[16:], 'Continue rewrote the checkpoint'
        report[name] = {'area4_before_exit': departure, 'arrived': coast(arrived),
                        'automatic_checkpoint': expected, 'checkpoint_sequence': sequence,
                        'before_continue': snapshot(restarted[2200]), 'restored': resumed}
        print('PASS:', name, resumed)

    carried_expected = {**seed_state, 'magic': 7, 'collected': list(seed_state['collected'])}
    carried_expected['collected'][STG1A] = 4
    assert report['area4-with-upgrades']['area4_before_exit'] == carried_expected

    # The automatic checkpoint uses the default STG2A spawn. Save at a
    # different x to distinguish position restoration from a fresh spawn.
    moved = run(args, 'move-and-save-in-stg2a', seeded_bram,
                [*continue_buttons, '2400:right:22', '2470:start:4'], (2390, 2469, 2700))
    assert coast(moved[2390]) == report['area4-with-upgrades']['restored']
    moved_state = coast(moved[2469])
    assert moved_state['position'][0] > 32 and snapshot(moved[2469]) == carried_expected
    assert scene(moved[2700]) == 1, 'START did not return to title'
    assert decode_checkpoint((seeded_bram / BRAM).read_bytes()) == (moved_state, (previous_sequence + 2) % 65536)
    moved_reboot = run(args, 'stg2a-moved-reboot', seeded_bram, continue_buttons, (2200, 2390))
    assert snapshot(moved_reboot[2200]) == DEFAULTS
    assert coast(moved_reboot[2390]) == moved_state
    report['stg2a-position-check'] = {'saved': moved_state, 'restored': coast(moved_reboot[2390])}
    print('PASS: cold Continue restored the non-spawn STG2A position', moved_state['position'])
    (args.output / 'handoff.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
