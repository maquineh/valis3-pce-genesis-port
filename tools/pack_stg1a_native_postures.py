#!/usr/bin/env python3
"""Pack retail crouching/airborne poses, corroborated by native SAT and VRAM."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from pack_stage_state import pack_sprite
from pce_state import decompress, parse_sections
from render_pce_state import decode_sprite
from rom_provenance import RomProvenance as R, track2_payload, track2_source

ROOT = Path(__file__).resolve().parents[1]
FRAME_IDS = (6, 7, 14, 15, 16, 17, 18, 19, 20, 21)
TILE_BASE, TILE_LIMIT = 644, 836  # old four-pose bank; tile 836 remains blank


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pack(source, output, emit=False):
    trace = json.loads((source / 'trace.json').read_text())
    raw = decompress(source / 'frame-0000.state.gz')
    assert digest(raw) == trace['frames'][0]['state_sha256']
    initial = parse_sections(raw)
    cd = initial['HuC']['CDRAM'][2]
    vram = initial['VDC']['VRAM'][2]
    track = track2_payload(ROOT)
    bank = track[R.PLAYER_TABLES_TRACK2:R.PLAYER_TABLES_TRACK2 + 8192]
    assert cd[0x8000:0xa000] == bank
    graphics = track[R.PLAYER_ARMORED_GRAPHICS:R.PLAYER_ARMORED_GRAPHICS + R.PLAYER_BANK_BYTES]
    assert vram[R.PLAYER_VRAM_START:R.PLAYER_VRAM_START + len(graphics)] == graphics
    mpr = list(initial['CPU']['MPR'][2])
    assert mpr[2:4] == [0x80, 0x81]
    ranges = []
    for start, end in ((0x418a, 0x4196), (R.PLAYER_CONTROL, 0x48ba),
                       (0x4982, 0x49b1), (R.PLAYER_POSE_CONTROL, 0x510f)):
        offset = start - R.ENGINE_BASE
        data = track[R.ENGINE_SECTOR*2048 + offset:R.ENGINE_SECTOR*2048 + offset + end-start]
        assert data == cd[offset:offset + end-start]
        ranges.append({'cpu_start': start, 'cpu_end_exclusive': end, 'sha256': digest(data)})
    descriptors, pieces, frames, assets, blob = {}, [], [], {}, bytearray()
    sprite_sources = []
    for frame_id in FRAME_IDS:
        pointer = struct.unpack_from('<H', bank, R.PLAYER_FRAME_POINTERS + 2*frame_id)[0]
        offset = pointer - 0xa000
        count = bank[offset]
        desc = [struct.unpack_from('<BbbH', bank, offset + 1 + i*5) for i in range(count)]
        descriptors[frame_id] = desc
        frames.append((len(pieces), count))
        for flags, y, x, pattern in desc:
            rows = decode_sprite(vram, pattern, flags << 8, high_byte_first=True)
            packed = bytes(pack_sprite(rows))
            width, height = len(rows[0]), len(rows)
            key = (width, height, packed)
            if key not in assets:
                assets[key] = len(blob)//32
                blob.extend(packed)
                sprite_sources.append({'pattern': pattern, 'attributes': flags << 8,
                    'tile_offset': assets[key], 'width': width, 'height': height,
                    'vram_byte': (pattern >> 1)*128, 'sha256': digest(packed)})
            pieces.append((assets[key], x, y-8, width, height))
    assert TILE_BASE + len(blob)//32 <= TILE_LIMIT, 'postures overlap the preserved blank tile'
    observed = {frame: [] for frame in FRAME_IDS}
    for entry in trace['frames']:
        update = entry['frame']
        state_raw = decompress(source / f'frame-{update:04d}.state.gz')
        assert digest(state_raw) == entry['state_sha256']
        state = parse_sections(state_raw)
        ram = state['MAIN']['BaseRAM'][2]
        frame_id = ram[0x46e]
        if frame_id not in descriptors:
            continue
        assert state['VDC']['VRAM'][2][0xa000:0xe000] == graphics
        assert state['VCE']['color_table'][2][672:704] == initial['VCE']['color_table'][2][672:704]
        x = ((ram[0x581]*256+ram[0x568]) - (ram[0x9e7]*256+ram[0x9e6]))//16
        y = ((ram[0x54f]*256+ram[0x536]) - (ram[0x9e9]*256+ram[0x9e8]))//16
        actual = [(attr >> 8, (yy & 1023)-64-y+8, (xx & 1023)-32-x, pattern)
                  for yy, xx, pattern, attr in struct.iter_unpack('<4H', state['VDC']['SAT'][2])
                  if attr & 15 == 5 and (yy & 1023)-64 < 224]
        assert actual == descriptors[frame_id], (update, frame_id, actual, descriptors[frame_id])
        observed[frame_id].append(update)
    assert all(observed.values()), 'every packed descriptor needs native execution evidence'
    durations, animations = [], []
    for animation in (6, 7, 8):
        ptr = struct.unpack_from('<H', bank, R.PLAYER_ANIMATION_POINTERS + 2*animation)[0]
        at = ptr-0xa000
        count = bank[at]
        assert count == 4
        sequence = [(bank[at+2*i-1], bank[at+2*i]) for i in range(count, 0, -1)]
        durations.append([ticks for ticks, frame in sequence])
        animations.append({'animation': animation, 'cpu_pointer': ptr, 'sequence': sequence})
        if animation in (7, 8):
            start = observed[sequence[0][1]][0]
            expected = [frame for ticks, frame in sequence for _ in range(ticks)]
            for tick, frame in enumerate(expected):
                assert start+tick in observed[frame], (animation, tick, frame)
    header = ['#ifndef VALIS3_STAGE1A_NATIVE_POSTURES_H', '#define VALIS3_STAGE1A_NATIVE_POSTURES_H', '',
        '/* Generated from retail bank $84 and native SAT by pack_stg1a_native_postures.py. */',
        f'#define STAGE1A_POSTURE_TILE_BASE {TILE_BASE}',
        f'#define STAGE1A_POSTURE_TILE_COUNT {len(blob)//32}',
        '#define STAGE1A_POSTURE_JUMP 0', '#define STAGE1A_POSTURE_FALL 1', '',
        'typedef struct { u8 tile; s8 x, y; u8 width, height; } Stage1APosturePiece;',
        'typedef struct { u8 first, count; } Stage1APostureFrame;', '',
        'static const Stage1APosturePiece stage1a_posture_pieces[] = {',
        *('  {%d, %d, %d, %d, %d},' % row for row in pieces), '};', '',
        'static const Stage1APostureFrame stage1a_posture_frames[] = {',
        *('  {%d, %d},' % row for row in frames), '};', '',
        'static const u8 stage1a_attack_durations[3][4] = {',
        *('  {' + ', '.join(map(str, row)) + '},' for row in durations), '};', '',
        'static const u8 stage1a_standing_attack_frames[4] = {0, 4, 8, 11};',
        '#endif', '']
    filename = 'stage1a_native_postures.bin'
    source_file, index01 = track2_source(ROOT)
    report = {'source': str(source), 'source_state_sha256': digest(raw),
        'track': 2, 'track_file': str(source_file), 'index01': index01, 'payload': [16, 2064],
        'engine_sector': R.ENGINE_SECTOR, 'mpr': mpr, 'engine_ranges': ranges,
        'player_table_offset': R.PLAYER_TABLES_TRACK2, 'player_table_sha256': digest(bank),
        'player_table_bank': 0x84, 'player_table_cpu_base': 0xa000,
        'graphics_payload_offset': R.PLAYER_ARMORED_GRAPHICS, 'graphics_sha256': digest(graphics),
        'tile_base': TILE_BASE, 'tile_count': len(blob)//32, 'preserved_blank_tile': TILE_LIMIT,
        'observed_frame_ids': observed, 'animations': animations, 'sprites': sprite_sources,
        'files': {filename: {'bytes': len(blob), 'sha256': digest(blob)}},
        'limits': 'Native body colors are unchanged. Existing weapon conversion remains separate.'}
    output.mkdir(parents=True, exist_ok=False)
    (output/filename).write_bytes(blob)
    (output/'stage1a_native_postures.h').write_text('\n'.join(header))
    (output/'manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    if emit:
        (ROOT/'game/res/gfx'/filename).write_bytes(blob)
        (ROOT/'game/src/stage1a_native_postures.h').write_text('\n'.join(header))
    print(json.dumps({k: report[k] for k in ('tile_base', 'tile_count', 'graphics_payload_offset', 'files')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--emit-game-assets', action='store_true')
    args = parser.parse_args()
    pack(args.source, args.output, args.emit_game_assets)
