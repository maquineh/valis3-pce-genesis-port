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


def type18_sprites(ram, tile_base, tile_count):
    sprites = []
    slot = 0
    for _ in range(80):
        assert slot < 80, 'invalid BIOS sprite link'
        y, size_link, attr, x = struct.unpack_from('<4H', ram, 0xF900 + slot * 8)
        tile = attr & 0x7FF
        if tile_base <= tile < tile_base + tile_count:
            sprites.append({'tile': tile, 'palette': (attr >> 13) & 3,
                            'rect': [(x & 0x1FF) - 128, (y & 0x3FF) - 128,
                                     ((size_link >> 10 & 3) + 1) * 8,
                                     ((size_link >> 8 & 3) + 1) * 8]})
        slot = size_link & 0x7F
        if not slot:
            return sprites
    raise AssertionError('unterminated BIOS sprite list')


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
    asset_header = (args.artifacts / 'src/stage1a_event_assets.h').read_text()
    type18_tiles = tuple(int(re.search(rf'^#define STAGE1A_ROOM1_TYPE18_TILE_{key} (\d+)$',
                                       asset_header, re.M)[1]) for key in ('BASE', 'COUNT'))
    wave = locals_['stage1a_wave']
    fixture = args.bram.read_bytes()
    offset = latest_checkpoint(fixture)
    end = offset + checkpoint_crc_offset(3)
    report = {}
    for room, x, y, frames, pulses in (
        (1, 32, 208, (2390, 2510, *range(2558, 2591), 2620, 2630, 2680),
         (2400, 2485, 2520, 2562, 2566, 2570, 2580, 2610, 2627)),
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
            if room == 1:
                observe = tuple(sorted(set(observe + tuple(range(2558, 2681)))))
            samples = run(args, name, save, inputs, observe, frames)
            shots = []
            for frame, ram in samples.items():
                assert ram[kernel['next_module'] ^ 1] == STG1A
                assert not ram[(wave + 5) ^ 1], f'weapon launched in scripted area {room + 1}'
                payload = ram[events:events + 5 * 22]
                tick_name = 'stage1a_room1_event_tick' if room == 1 else 'stage1a_room2_script_tick'
                tick = struct.unpack_from('<H', ram, locals_[tick_name])[0]
                shot = {'frame': frame, 'event_tick': tick, 'event_state_sha256': sha256(payload).hexdigest(),
                        'player_hp': ram[kernel['campaign_items'] ^ 1]}
                if room == 1:
                    actor_kind, actor_frame = payload[23 ^ 1], payload[25 ^ 1]
                    sprites = type18_sprites(ram, *type18_tiles)
                    assert actor_kind == (16 if tick < 216 else 18), (tick, actor_kind)
                    assert bool(sprites) == (216 <= tick < 283), (tick, sprites)
                    shot.update(actor_type=actor_kind, actor_frame=actor_frame, type18_sprites=sprites)
                    if actor_kind == 18:
                        assert payload[3 ^ 1] == 255, 'Type 17 did not retire'
                        assert actor_frame == 52 + (tick - 216) // 2 % 8
                        assert struct.unpack_from('<3H', ram, 0xFB80 + 59 * 2) == (0x44, 0x88, 0xCC)
                if frame in frames:
                    image = args.output / name / f'frame_{frame:04d}.png'
                    shot['frame_sha256'] = sha256(image.read_bytes()).hexdigest()
                shots.append(shot)
            runs[mode] = shots
        assert runs['control'] == runs['action'], (room, runs)
        matched = runs['action']
        assert len({sample['event_tick'] for sample in matched}) > 1
        assert len({sample['frame_sha256'] for sample in matched if 'frame_sha256' in sample}) > 1
        report[room + 1] = {'actor_types': [16, 17, 18] if room == 1 else [19, 20, 22],
                            'input_pulses': list(pulses), 'matched_control': matched}
        if room == 1:
            first = next(sample for sample in matched if sample['type18_sprites'])
            assert first['event_tick'] == 216 and first['actor_frame'] == 52
            assert first['type18_sprites'] == [{'tile': type18_tiles[0], 'palette': 3, 'rect': [176, 8, 16, 32]}]
            shown = [sample for sample in matched if sample['type18_sprites']]
            assert {sample['actor_frame'] for sample in shown} == set(range(52, 60))
            assert any(sample['event_tick'] == 334 for sample in matched)
            report[2]['first_type18'] = first
            report[2]['last_type18'] = shown[-1]
            print(f"PASS: Type 18 appears on source update 216 at PAL frame {first['frame']}")
        print(f'PASS: PAL area {room + 1}, {len(frames)} identical rendered frames with and without A/C')
    (args.output / 'pal-event-actions.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
