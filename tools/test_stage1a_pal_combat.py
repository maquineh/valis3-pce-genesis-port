"""Verify Type 2 contact, invulnerability and dash damage in PAL gameplay."""

import argparse
import ctypes as ct
import json
from pathlib import Path
import struct
import sys

import test_megacd_libretro as harness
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
    flyer_offset = symbols(build, 'stage1a')['stage1a_type2']
    inventory = kernel['campaign_items']

    fixture = bytearray(args.bram.read_bytes())
    offset = latest_checkpoint(fixture)
    assert fixture[offset + 12] == 24
    # Begin at area 4 with the normal inventory and health from a real save.
    # Only scene and position change in each isolated copy of the BRAM.
    struct.pack_into('>BBHH', fixture, offset + 4, STG1A, 1, 0x9820, 208)
    end = offset + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, end, crc16_ccitt(fixture[offset:end]))

    def state(ram):
        assert ram[kernel['next_module'] ^ 1] == STG1A, 'left the encounter early'
        x_q4, y_q4, trace_index = struct.unpack_from('<hhH', ram, flyer_offset)
        active, frame, contact, hp, hit_timer, player_hit_timer, path_started = (
            ram[(flyer_offset + i) ^ 1] for i in range(6, 13))
        return {'player_hp': ram[inventory ^ 1],
                'player_invulnerability': player_hit_timer,
                'enemy_hp': hp, 'enemy_x': x_q4 / 16, 'enemy_y': y_q4 / 16,
                'enemy_active': active, 'enemy_frame': frame,
                'enemy_contact_active': contact, 'enemy_trace_index': trace_index,
                'enemy_hit_timer': hit_timer, 'enemy_path_started': path_started}

    menu = ['2230:down:4', '2270:start:4', '2480:right:130']
    dash_controls = ['2610:left:52', '2730:right:1', '2749:start:3', '2749:down:3']
    results = {}
    for name, controls, frames, images in (
        ('standing', ['2610:left:42'], (2595, 2596, *range(2738, 2789)), (2748,)),
        ('dash', dash_controls,
         (2595, 2596, 2742, 2748, 2749, 2750, 2751, 2752, 2760), (2748, 2750)),
    ):
        save_dir = args.output / (name + '-save')
        save_dir.mkdir()
        (save_dir / BRAM).write_bytes(fixture)
        ram = run(args, name, save_dir, [*menu, *controls], frames, images)
        samples = {frame: state(data) for frame, data in ram.items()}
        assert not samples[2595]['enemy_active'] and not samples[2596]['enemy_active']
        results[name] = samples

    standing = results['standing']
    assert standing[2742]['enemy_active'] and standing[2742]['enemy_hp'] == 2
    contact_frame = next((frame for frame in sorted(standing)
                          if frame >= 2742 and standing[frame]['player_hp'] == 22), None)
    assert contact_frame is not None
    assert standing[contact_frame]['player_invulnerability'] == 90
    assert all(standing[f]['player_hp'] == 22 and standing[f]['enemy_hp'] == 2
               for f in standing if f >= contact_frame)
    assert 0 < standing[2788]['player_invulnerability'] < 90

    dash = results['dash']
    assert dash[2742]['enemy_active'] and dash[2748]['enemy_hp'] == 2
    hit = next((frame for frame in (2749, 2750, 2751, 2752) if not dash[frame]['enemy_hp']), None)
    assert hit is not None and dash[2760]['enemy_hp'] == 0, dash
    assert all(sample['player_hp'] == 24 and not sample['player_invulnerability'] for sample in dash.values())
    results['dash_hit_frame'] = hit

    # A normal Type 2 only has 2 HP. Give it 20 HP immediately before the
    # same dash to measure the full hit without saturation at zero.
    unclamped = {}
    def sample_unclamped(core, frame):
        if not 2749 <= frame <= 2755:
            return
        ram = (ct.c_ubyte * 65536).from_address(core.retro_get_memory_data(2))
        if frame == 2749:
            assert state(ram) == dash[2748]
            ram[(flyer_offset + 9) ^ 1] = 20
        unclamped[frame] = state(ram)

    sys.argv = [sys.argv[0], '--core', str(args.core), '--system', str(args.system), '--cue', str(args.cue),
                '--output', str(args.output / 'dash-unclamped'), '--save-dir', str(args.output / 'dash-save'),
                '--frames', '2756', '--script-only', '--no-audio-file', '--expect-video', 'pal']
    for event in ['600:start:4', *menu, *dash_controls]:
        sys.argv += ['--event', event]
    harness.main(before_frame=sample_unclamped)
    assert unclamped[2749]['enemy_hp'] == 20
    assert unclamped[hit + 1]['enemy_hp'] == 17 and unclamped[hit + 1]['enemy_hit_timer'] in (9, 10)
    assert unclamped[2755]['enemy_hp'] == 17 and unclamped[2755]['player_hp'] == 24
    results['dash_with_20_enemy_hp'] = unclamped
    (args.output / 'combat.json').write_text(json.dumps(results, indent=2) + '\n')
    print(f'PASS: PAL standing contact 24 -> 22 HP; dash defeats the 2-HP enemy at frame {hit} and deals 3 damage')


if __name__ == '__main__':
    main()
