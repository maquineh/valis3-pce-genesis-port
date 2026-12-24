#!/usr/bin/env python3
"""Pack area-4 armor from native PCE VRAM/VCE, retaining the traced pose layout.

Area 2 continues to use its earlier costume. Attack and hurt tables share
pattern addresses across costumes, but their pixels and palette are different.
"""
import argparse
from collections import Counter
import json
import re
import struct
from pathlib import Path

from pack_stage_state import pack_sprite
from pack_stg1a_room1_walk import DESCRIPTORS
from pack_stg1a_event_objects_md import color_map
from pce2md import pce_color_to_md
from pce_input_oracle import ROOT, digest
from pce_state import decompress, parse_sections
from render_pce_state import decode_sprite

GFX = ROOT / 'game/res/gfx'
# pattern, baked dimensions/flips, source palette. All nonblank entries were
# identified by exact reconstruction of the old bank from the original mc1.
# The blank sword tip is identified by the retail II trace (pattern 872).
# Entry 4 is the separate static stage object, whose previous conversion stays.
ACTION_SOURCES = (
    (872, 0x0000, 6), (864, 0x1000, 6),
    (776, 0x0100, 5), (768, 0x1100, 5), None,
    (772, 0x0000, 5), (784, 0x0100, 5),
    (812, 0x0000, 5), (780, 0x0100, 5),
    (814, 0x0000, 5), (808, 0x0100, 5),
    (800, 0x1100, 5), (688, 0x1100, 5),
    (664, 0x1100, 5), (840, 0x0100, 5),
    (836, 0x0100, 5), (728, 0x0000, 5),
    (696, 0x1100, 5), (664, 0x1100, 5),
    (688, 0x1100, 5), (656, 0x1100, 5),
    (744, 0x0100, 5), (736, 0x1100, 5),
    (712, 0x0100, 5), (704, 0x1100, 5),
)


def table(text, name):
    body = text.split(name, 1)[1].split('= {', 1)[1].split('};', 1)[0]
    return [tuple(map(int, re.findall(r'-?\d+', row)))
            for row in re.findall(r'\{([^{}]+)\}', body)]


def pack(state_path, output, emit=False):
    raw = decompress(state_path)
    state = parse_sections(raw)
    ram = state['MAIN']['BaseRAM'][2]
    assert ram[0x379] == 3 and ram[0x378] == 0, 'expected area 4, Yuko'
    cd, vram = state['HuC']['CDRAM'][2], state['VDC']['VRAM'][2]
    assert cd[0xA000:0xA005] == b'STG1A'
    cram = struct.unpack('<512H', state['VCE']['color_table'][2])
    colors = [pce_color_to_md(c) for c in cram[336:352]]
    source_palettes = {p: [pce_color_to_md(c) for c in cram[256+p*16:272+p*16]] for p in (5, 6)}
    maps = {p: color_map(c, colors * 4, [0]+[1]*15)[3] for p, c in source_palettes.items()}
    header = (ROOT / 'game/src/stage1a_action_assets.h').read_text()
    assets = table(header, 'stage1a_action_assets[')
    assert len(assets) == len(ACTION_SOURCES)
    blob = bytearray((GFX / 'stage1a_action_sprites.bin').read_bytes())
    source_rows = []
    for index, ((offset, width, height, line), source) in enumerate(zip(assets, ACTION_SOURCES)):
        if source is None:
            source_rows.append({'id': index, 'preserved_static_object': True})
            continue
        pattern, attr, palette = source
        rows = decode_sprite(vram, pattern, attr, high_byte_first=True)
        assert (len(rows), len(rows[0]), line) == (height, width, 3)
        mapping = maps[palette]
        packed = pack_sprite([[mapping[v] for v in row] for row in rows])
        assert len(packed) == width * height // 2
        blob[offset*32:offset*32+len(packed)] = packed
        counts = Counter(v for row in rows for v in row if v)
        changed = sum(n for v, n in counts.items() if source_palettes[palette][v] != colors[mapping[v]])
        source_rows.append({'id': index, 'vram_pattern': pattern, 'attributes': attr,
                            'vram_word_address': (pattern >> 1)*64, 'palette': palette,
                            'tile_offset': offset, 'pixels': sum(counts.values()),
                            'remapped_color_pixels': changed})

    walk = bytearray()
    offsets, pieces, frames = {}, [], []
    for descriptor in DESCRIPTORS:
        count = cd[descriptor]
        frames.append((len(pieces), count))
        order = (1, 2, 0) if descriptor == DESCRIPTORS[0] else range(count)
        for index in order:
            flags, y, x, pattern = struct.unpack_from('<BbbH', cd, descriptor+1+index*5)
            attr = flags << 8
            rows = decode_sprite(vram, pattern, attr, high_byte_first=True)
            key = pattern, attr
            if key not in offsets:
                offsets[key] = len(walk)//32
                walk.extend(pack_sprite(rows))
            pieces.append((offsets[key], x, y-8, len(rows[0]), len(rows)))
    walk_header = (ROOT / 'game/src/stage1a_room1_walk.h').read_text()
    assert pieces == table(walk_header, 'stage1a_room1_walk_pieces[')
    assert frames == table(walk_header, 'stage1a_room1_walk_frames[')
    files = {'stage1a_action_sprites.bin': bytes(blob), 'stage1a_room3_walk_tiles.bin': bytes(walk)}
    for name in ('stage1a_room3_pal.bin', 'stage1a_room3_type2_pal.bin'):
        palette = bytearray((GFX / name).read_bytes())
        # Only the player's line changes. HUD, terrain, Type 2 and items keep
        # their existing palette slots and their separately measured limits.
        struct.pack_into('>16H', palette, 98, *colors)
        files[name] = bytes(palette)
    report = {
        'source_state': str(state_path), 'source_raw_sha256': digest(raw),
        'stage': 'STG1A', 'room': 3, 'character': 0,
        'pc': int.from_bytes(state['CPU']['PC'][2], 'little'),
        'mpr': list(state['CPU']['MPR'][2]),
        'player_vram_bytes': [0xA000, 0xE000], 'player_vram_sha256': digest(vram[0xA000:0xE000]),
        'vce_player_words': list(cram[336:352]), 'action_sources': source_rows,
        'walk_descriptors_cdram': list(DESCRIPTORS), 'walk_tiles': len(walk)//32,
        'action_tiles': len(blob)//32,
        'limits': 'Hurt and walking use captured armor. Attack/dash retain traced geometry; native action acceptance is separate (docs/stg1a-native-actions.md). Weapon color loss remains explicit. Static object and backgrounds are unchanged.',
        'files': {name: {'bytes': len(data), 'sha256': digest(data)} for name, data in files.items()},
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        (output / name).write_bytes(data)
        if emit:
            (GFX / name).write_bytes(data)
    (output / 'manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--emit-game-assets', action='store_true')
    args = parser.parse_args()
    report = pack(args.state, args.output, args.emit_game_assets)
    print(json.dumps({'walk_tiles': report['walk_tiles'], 'action_tiles': report['action_tiles'],
                      'remapped_color_pixels': sum(s.get('remapped_color_pixels', 0) for s in report['action_sources']),
                      'files': report['files']}, indent=2))
