#!/usr/bin/env python3
"""Decode matching symbol maps and RAM dumps from the room-2 palette probes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct


def read_probe(game, ram_path):
    listing = game / 'build/stage1a.mmd.elf.sym'
    symbols = {}
    for line in listing.read_text().splitlines():
        parts = line.split()
        if len(parts) == 3:
            symbols[parts[2]] = int(parts[0], 16)
    iso = (game / 'valis3.iso').read_bytes()
    module = (game / 'disc/stage1a.mmd').read_bytes()
    palette = (game / 'res/gfx/stage1a_room2_script_pal_late.bin').read_bytes()
    if iso.find(module) < 0 or module.find(palette) < 0:
        raise ValueError(f'ISO and stage1a module do not match in {game}')
    expected = list(struct.unpack('>64H', palette[2:]))
    ram = ram_path.read_bytes()

    def words(name, count, extra=0):
        offset = (symbols[name] + extra) & 0xffff
        return list(struct.unpack_from(f'<{count}H', ram, offset))

    def differences(actual, wanted, first=0):
        return [{'index': i + first, 'actual': value, 'expected': wanted[i]}
                for i, value in enumerate(actual) if value != wanted[i]]

    if words('stage1a_room2_palette_trace', 1)[0] != 0x5AA5:
        raise ValueError(f'palette trace did not reach its marker in {ram_path}')
    stage_addr = symbols['stage1a_room2_palette_trace_stage'] & 0xffff
    if ram[stage_addr ^ 1] != 7:
        raise ValueError(f'palette trace did not complete in {ram_path}')
    marked = expected[51:]
    marked[12] = 0x003F  # Both probes deliberately overwrite entry 63.
    stages = []
    for index, label in enumerate(('after_switch', 'after_actor_tiles',
                                   'after_script_sprites', 'after_event_sprites',
                                   'after_sat_copy', 'after_vblank')):
        value = words('stage1a_room2_palette_stages', 13, index * 26)
        stages.append({'stage': label, 'words': value,
                       'mismatches_against_marked_palette': differences(value, marked, 51)})
    return {'iso_sha256': sha256(iso).hexdigest(),
            'module_sha256': sha256(module).hexdigest(),
            'symbols_sha256': sha256(listing.read_bytes()).hexdigest(),
            'ram_sha256': sha256(ram).hexdigest(),
            'script_tick': words('stage1a_room2_script_tick', 1)[0],
            'source_mismatches': differences(words('stage1a_room2_palette_source_trace', 64), expected),
            'cache_after_upload_mismatches': differences(words('stage1a_room2_palette_cache_trace', 64), expected),
            'stages': stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before-game', 'before-ram', 'after-game', 'after-ram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    before = read_probe(args.before_game, args.before_ram)
    after = read_probe(args.after_game, args.after_ram)
    for probe in (before, after):
        if probe['source_mismatches'] or probe['cache_after_upload_mismatches']:
            raise AssertionError('palette upload did not finish before the later overwrite')
    if any(row['mismatches_against_marked_palette'] for row in before['stages'][:3]):
        raise AssertionError('old trace changed before event sprite rendering')
    if len(before['stages'][3]['mismatches_against_marked_palette']) != 13:
        raise AssertionError('old trace did not reproduce all 13 overwritten words')
    if any(row['mismatches_against_marked_palette'] for row in after['stages']):
        raise AssertionError('relocated stack did not preserve the marked palette')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'before': before, 'after': after}, indent=2) + '\n', encoding='utf-8')
    print('PASS: 64-entry upload; 13 old overwrites during event rendering; relocated stack preserves all 13')


if __name__ == '__main__':
    main()
