#!/usr/bin/env python3
"""Capture the NTSC area-4 contact route on Genesis Plus GX with isolated BRAM."""
import argparse
import ctypes as ct
import hashlib
import json
import struct
import sys
from pathlib import Path

import test_megacd_libretro as harness
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


def gx_audio_state(state, samples):
    """Decode the local GX 1.7.6 Linux core's little-endian SCD context.

    scd/gfx/cdc/cdd_context_save precede pcm_context_save with respectively
    526, 28, 18769 and 33 bytes. pcm.h has eight 16-byte channel records,
    four output bytes and four controls before the 64 KiB sample RAM.
    """
    assert state[:16] == b'GENPLUS-GX 1.7.6', 'unsupported GX serialization'
    gate = state.find(b'SCD!') + 4
    assert gate == 0x234ca, 'unsupported GX sound/CPU serialization layout'
    pcm = gate + 526 + 28 + 18769 + 33
    channels = []
    for index in range(2):
        values = struct.unpack_from('<IIHHBB', state, pcm + index * 16)
        channels.append(dict(zip(('address_q11', 'start_q11', 'loop', 'pitch', 'env', 'pan'), values)))
    bank, enabled, active, selected = struct.unpack_from('4B', state, pcm + 132)
    return {'command': struct.unpack_from('<H', state, gate + 0x10)[0],
            'parameter': struct.unpack_from('<H', state, gate + 0x12)[0],
            'status': struct.unpack_from('<H', state, gate + 0x20)[0],
            'samples_loaded': state[pcm + 136:pcm + 136 + len(samples)] == samples,
            'bank': bank, 'enabled': enabled, 'active_channels': active,
            'selected_channel': selected, 'channels': channels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--dash', action='store_true', help='dash into Type 2 before normal contact')
    parser.add_argument('--enemy-hp', type=int, choices=(2, 20), default=2,
                        help='20 measures dash damage without saturation; changes isolated emulated RAM')
    parser.add_argument('--pickup-present', action='store_true',
                        help='leave the area-4 campaign pickup available on the route')
    parser.add_argument('--strict-timing', action='store_true',
                        help='require one enemy update per video frame, including sounds')
    parser.add_argument('--audio', action='store_true', help='record audio and PCM/command state per frame')
    args = parser.parse_args()
    if args.enemy_hp != 2 and not args.dash:
        parser.error('--enemy-hp 20 requires --dash')
    args.output.mkdir(parents=True, exist_ok=False)
    save = args.output / 'save'
    save.mkdir()
    fixture = bytearray(args.bram.read_bytes())
    offset = latest_checkpoint(fixture)
    struct.pack_into('>BBHH', fixture, offset + 4, 11, 1, 0x9820, 208)
    fixture[offset + 12:offset + 18] = bytes((24, 0, 1, 0, 255, 3))
    fixture[offset + 18:offset + 60] = bytes(42)
    # This already-collected item isolates contact from the campaign pickup
    # at x=112, which otherwise blocks updates during its audio command.
    if not args.pickup_present:
        struct.pack_into('>H', fixture, offset + 18 + 11 * 2, 4)
    end = offset + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, end, crc16_ccitt(fixture[offset:end]))
    (save / 'scd_U.brm').write_bytes(fixture)
    kernel = symbols(args.artifacts / 'build', 'ipx')
    stage = symbols(args.artifacts / 'build', 'stage1a')
    rows = []
    loaded = {}
    samples = (Path(__file__).resolve().parents[1] / 'game/res/audio/city_sfx.bin').read_bytes()

    def before(core, frame):
        loaded['core'] = core
        if args.dash and args.enemy_hp == 20 and frame == 2840:
            ram = (ct.c_ubyte * 65536).from_address(core.retro_get_memory_data(2))
            assert ram[(stage['stage1a_type2'] + 9) ^ 1] == 2
            ram[(stage['stage1a_type2'] + 9) ^ 1] = 20

    def after(frame, video):
        if frame < 2350:
            return
        core = loaded['core']
        ram = ct.string_at(core.retro_get_memory_data(2), 65536)
        off = stage['stage1a_type2']
        x, y, trace_index = struct.unpack_from('<hhH', ram, off)
        row = {'frame': frame, 'scene': ram[kernel['next_module'] ^ 1],
               'hp': ram[kernel['campaign_items'] ^ 1],
               'magic': ram[(kernel['campaign_items'] + 4) ^ 1],
               'collected': struct.unpack_from('<H', ram, kernel['campaign_items'] + 6 + 11 * 2)[0],
               'enemy_x_q4': x, 'enemy_y_q4': y, 'enemy_trace': trace_index,
               'enemy_active': ram[(off + 6) ^ 1],
               'enemy_hp': ram[(off + 9) ^ 1],
               'hurt_timer': ram[(off + 11) ^ 1]}
        rows.append(row)
        capture = row['scene'] == 11 and (43 <= row['hurt_timer'] <= 90 or args.dash and 2840 <= frame <= 2860)
        if capture or args.audio:
            size = core.retro_serialize_size()
            state = ct.create_string_buffer(size)
            assert core.retro_serialize(state, size)
            if args.audio:
                row['audio'] = gx_audio_state(state.raw, samples)
        if capture:
            (args.output / f'state_{frame:04d}.bin').write_bytes(state.raw)
            harness.write_png(args.output / f'frame_{frame:04d}.png', video)

    sys.argv = [sys.argv[0], '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output),
                '--save-dir', str(save), '--frames', '2890' if args.dash else '2950', '--script-only',
                '--expect-video', 'ntsc']
    if not args.audio:
        sys.argv += ['--no-audio-file']
    events = ('600:start:4', '2230:down:4', '2270:start:4',
              '2527:right:141', '2668:left:39')
    if args.dash:
        events += ('2830:right:1', '2842:start:3', '2842:down:3')
    for event in events:
        sys.argv += ['--event', event]
    harness.main(before_frame=before, after_frame=after)
    report = {'route': list(events), 'fixture': 'area 4, x=32 y=208, default stats',
              'pickup_present': args.pickup_present,
              'dash': args.dash, 'enemy_hp_override': args.enemy_hp if args.dash else None,
              'core_sha256': hashlib.sha256(args.core.read_bytes()).hexdigest(),
              'cue': str(args.cue), 'frames': rows}
    (args.output / 'trace.json').write_text(json.dumps(report, indent=2) + '\n')
    if args.dash:
        encounter = [row for row in rows if row['frame'] >= 2840]
        assert all(row['hp'] == 24 and not row['hurt_timer'] for row in rows), 'dash injured player'
        assert min(row['enemy_hp'] for row in encounter) == max(0, args.enemy_hp - 3), encounter
        print(f'PASS: dash enemy HP {args.enemy_hp} -> {encounter[-1]["enemy_hp"]}, player HP 24')
        return
    hits = [row for i, row in enumerate(rows) if row['hurt_timer'] == 90
            and (not i or rows[i - 1]['hurt_timer'] != 90)]
    health_changes = [row for i, row in enumerate(rows) if i and row['hp'] != rows[i - 1]['hp']]
    assert len(hits) == 2 and [row['hp'] for row in health_changes] == [22, 20], (hits, health_changes)
    assert hits[1]['enemy_trace'] - hits[0]['enemy_trace'] == 90, hits
    if args.pickup_present:
        assert rows[-1]['magic'] == 7 and rows[-1]['collected'] & 4, 'fire pickup was not collected'
    if args.strict_timing:
        assert hits[1]['frame'] - hits[0]['frame'] == 90, hits
        # The kernel sets next_module before loading/initializing Word RAM.
        # Restrict this check to the replay, after STG1A has entered gameplay.
        active = [row for row in rows if row['frame'] >= 2527 and row['enemy_active']]
        assert all(b['enemy_trace'] == a['enemy_trace'] + 1
                   for a, b in zip(active, active[1:])), 'enemy updates stalled'
    print('PASS: two contacts, 24 -> 22 -> 20 HP, 90 enemy updates between contacts:', hits)


if __name__ == '__main__':
    main()
