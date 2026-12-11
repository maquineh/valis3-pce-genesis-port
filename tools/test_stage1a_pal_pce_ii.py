"""Check the PCE-II weapon action and Type 2 in European Mega CD gameplay."""

import argparse
import ctypes as ct
import json
from pathlib import Path
import struct
import sys

import test_megacd_libretro as harness
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import BRAM, STG1A, latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--case', choices=('charged', 'quick', 'away', 'control', 'dash', 'spell'), required=True)
    parser.add_argument('--measure', action='store_true', help='give Type 2 20 HP to measure unsaturated damage')
    parser.add_argument('--gameplay-frame-offset', type=int, default=0,
                        help='shift gameplay input and observations if CD loading changes')
    args = parser.parse_args()
    if args.measure and args.case not in ('charged', 'quick'):
        parser.error('--measure requires charged or quick')
    args.output.mkdir(parents=True)
    build = args.artifacts / 'build'
    kernel = symbols(build, 'ipx')
    locals_ = symbols(build, 'stage1a')
    flyer, wave = (locals_[key] for key in ('stage1a_type2', 'stage1a_wave'))

    fixture = bytearray(args.bram.read_bytes())
    offset = latest_checkpoint(fixture)
    assert fixture[offset + 12] == 24
    struct.pack_into('>BBHH', fixture, offset + 4, STG1A, 1, 0x9820, 208)
    end = offset + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, end, crc16_ccitt(fixture[offset:end]))
    (args.output / BRAM).write_bytes(fixture)

    inputs = ['600:start:4', '2230:down:4', '2270:start:4', '2480:right:117']
    controls = {
        'charged': ['2597:left:42', '2728:right:1', '2736:a:3'],
        'quick': ['2597:left:42', '2716:a:3', '2738:right:1', '2742:y:3'],
        'away': ['2597:left:42', '2736:a:3'],
        'control': ['2597:left:42'],
        'dash': ['2597:left:52', '2730:right:1', '2749:start:3', '2749:down:3'],
        'spell': ['2597:left:42', '2736:up:3', '2736:a:3'],
    }
    core = ct.CDLL(str(args.core.resolve()))
    core.retro_get_memory_data.argtypes = [ct.c_uint]
    core.retro_get_memory_data.restype = ct.c_void_p
    frames = {}
    offset_frames = args.gameplay_frame_offset

    def before_frame(_, frame):
        if not args.measure or frame != 2734 + offset_frames:
            return
        ram = (ct.c_ubyte * 65536).from_address(core.retro_get_memory_data(2))
        assert ram[(flyer + 9) ^ 1] == 2
        ram[(flyer + 9) ^ 1] = 20

    def after_frame(frame, _):
        frame -= offset_frames
        if not 2715 <= frame <= 2770:
            return
        ram = (ct.c_ubyte * 65536).from_address(core.retro_get_memory_data(2))
        assert ram[kernel['next_module'] ^ 1] == STG1A
        ex, ey, trace = struct.unpack_from('<hhH', ram, flyer)
        wx, wy = struct.unpack_from('<hh', ram, wave)
        # The core exposes each 68000 word in little-endian byte order.
        dx = ct.c_int8(ram[(wave + 4) ^ 1]).value
        frames[frame] = {'player_hp': ram[kernel['campaign_items'] ^ 1],
                         'player_mp': ram[(kernel['campaign_items'] + 1) ^ 1],
                         'enemy_hp': ram[(flyer + 9) ^ 1], 'enemy_hit_timer': ram[(flyer + 10) ^ 1],
                         'enemy_position': [ex / 16, ey / 16], 'enemy_path_frame': trace,
                         'wave_position': [wx, wy], 'wave_dx': dx, 'wave_ticks': ram[(wave + 5) ^ 1],
                         'wave_damage': ram[(wave + 6) ^ 1], 'wave_hit': bool(ram[(wave + 7) ^ 1])}

    sys.argv = [sys.argv[0], '--core', str(args.core), '--system', str(args.system), '--cue', str(args.cue),
                '--output', str(args.output), '--frames', str(2771 + offset_frames),
                '--script-only', '--no-audio-file', '--expect-video', 'pal']
    for capture in (2741, 2743, 2750):
        sys.argv += ['--capture', str(capture + offset_frames)]
    for event in inputs + controls[args.case]:
        frame, buttons = event.split(':', 1)
        if int(frame) >= 2480:
            event = f'{int(frame) + offset_frames}:{buttons}'
        sys.argv += ['--event', event]
    harness.main(before_frame=before_frame, after_frame=after_frame)
    report = {frame + offset_frames: row for frame, row in frames.items()}
    (args.output / 'action.json').write_text(json.dumps(report, indent=2) + '\n')

    finish = frames[2770]
    if args.case in ('charged', 'quick'):
        damage = 3 if args.case == 'charged' else 2
        hit = next((frame for frame, row in frames.items() if row['wave_hit']), None)
        assert hit is not None, 'PCE-II projectile missed'
        shot = frames[hit]
        assert shot['wave_damage'] == damage and shot['wave_dx'] == 2
        assert shot['enemy_hp'] == finish['enemy_hp'] == (20 - damage if args.measure else 0)
        assert shot['player_hp'] == 24
        assert shot['enemy_hit_timer'] == (10 if args.measure else 0)
        if args.case == 'charged':
            assert frames[2739]['wave_ticks'] and not frames[2739]['wave_hit']
            assert shot['wave_position'][0] > frames[2739]['wave_position'][0]
            assert frames[2754]['wave_ticks'] > 0
        else:
            assert frames[2727]['wave_dx'] == -2 and frames[2727]['wave_damage'] == 3
            assert frames[2750]['wave_ticks'] == 0
        print(f'PASS: {args.case} wave dealt {damage} at PAL frame {hit + offset_frames}, enemy HP {shot["enemy_hp"]}')
    elif args.case == 'dash':
        assert not any(row['wave_ticks'] for row in frames.values())
        assert finish['enemy_hp'] == 0 and finish['player_hp'] == 24
        print('PASS: RUN+DOWN still defeats Type 2 without launching the PCE-II wave')
    elif args.case == 'spell':
        assert not any(row['wave_ticks'] for row in frames.values())
        assert frames[2715]['player_mp'] == 8 and finish['player_mp'] == 4
        print('PASS: UP+C spends 4 MP on fire and launches no normal weapon wave')
    else:
        assert all(row['enemy_hp'] == 2 and not row['wave_hit'] for row in frames.values())
        assert finish['player_hp'] == 22
        if args.case == 'away':
            assert frames[2741]['wave_dx'] == -2 and frames[2741]['wave_ticks']
        print(f'PASS: {args.case} leaves Type 2 at 2 HP and player contact applies 2 damage')


if __name__ == '__main__':
    main()
