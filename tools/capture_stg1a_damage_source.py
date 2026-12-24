#!/usr/bin/env python3
"""Reconstruct area-4 damage from the supplied PCE save, with explicit limits."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_action_loop import snapshot
from probe_stg1a_event_objects import make_system
from probe_stg1a_stream import STATE, initialize_room, write_work
from probe_stg1a_type2_encounter import call_source_frame_with_sound_skips, frame_record
from rom_provenance import track2_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--syscard', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    state = parse(decompress(str(args.state)))
    assert state['CDRAM'][2][0xA000:0xA005] == b'STG1A'
    emu = make_system(state, args.syscard.read_bytes())
    args.output.mkdir(parents=True, exist_ok=False)
    initialize_room(emu, 3)
    frames = []
    for update in range(1, 408):
        hold = 0x20 if update <= 141 else 0x80 if update <= 180 else 0
        emu.cpu.zp_write(0x22, 0)
        emu.cpu.zp_write(0x23, hold)
        write_work(emu, 0x3039, 0)
        write_work(emu, 0x303A, hold)
        returned, steps, skipped = call_source_frame_with_sound_skips(emu)
        row = frame_record(emu, update, hold, returned, steps)
        row.update(snapshot(emu, update, 0, hold))
        row['skipped_sound_calls'] = skipped
        row['mpr'] = list(emu.cpu.mpr)
        frames.append(row)
        if 317 <= update <= 364:
            (args.output / f'vram_{update:04d}.bin').write_bytes(bytes(emu.vram))
            (args.output / f'cram_{update:04d}.bin').write_bytes(struct.pack('<512H', *emu.cram))
        if update % 100 == 0:
            print(f'PCE update {update}', flush=True)
    root = Path(__file__).resolve().parents[1]
    track, index = track2_source(root)
    report = {
        'scope': 'Original $42D8 code with synthetic VBlank and three PSG calls skipped; not native Mednafen gameplay.',
        'source_state': str(args.state),
        'source_state_sha256': hashlib.sha256(args.state.read_bytes()).hexdigest(),
        'source_disc': str(track), 'track': 2, 'index01_sector': index,
        'sector_bytes': 2352, 'user_bytes': [16, 2064],
        'route': 'RIGHT 1-141, LEFT 142-180, neutral 181-407',
        'traces': frames,
    }
    (args.output / 'trace.json').write_text(json.dumps(report, indent=2) + '\n')
    assert frames[316]['player_hp'] == 22 and frames[316]['player_damage_timer'] == 90
    assert frames[406]['player_hp'] == 20 and frames[406]['player_damage_timer'] == 90
    print('PASS: source contacts at updates 317 and 407; 48 VRAM/VCE snapshots')


if __name__ == '__main__':
    main()
