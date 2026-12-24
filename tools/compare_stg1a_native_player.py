#!/usr/bin/env python3
"""Compare native PCE hurt visibility, armor pixels and color with a GX replay.

Both cores display the SAT from the preceding update. PCE screen coordinates
start three lines into its 256x243 callback; the target uses 320x224. Hidden
frames are checked through the complete sprite alpha mask and clock phase.
Video checks cover opaque player pixels, not the different backgrounds.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from compare_stg1a_damage import gx_video, render_md_player, rgb3
from pce2md import pce_color_to_md
from pce_state import decompress, parse_sections
from render_pce_state import decode_sprite


def native_player(state):
    vram = state['VDC']['VRAM'][2]
    colors = struct.unpack('<512H', state['VCE']['color_table'][2])
    pieces = []
    for slot, (y, x, pattern, attr) in enumerate(struct.iter_unpack('<4H', state['VDC']['SAT'][2])):
        if attr & 15 == 5:
            assert 640 <= pattern < 864, (slot, pattern, attr)
            pieces.append({'slot': slot, 'x': (x & 1023) - 32,
                           'y': (y & 1023) - 64, 'pattern': pattern, 'attr': attr})
    canvas = np.zeros((224, 256, 4), dtype=np.uint8)
    for piece in reversed(pieces):
        pixels = decode_sprite(vram, piece['pattern'], piece['attr'], high_byte_first=True)
        for y, row in enumerate(pixels):
            for x, index in enumerate(row):
                xx, yy = piece['x'] + x, piece['y'] + y
                if index and 0 <= xx < 256 and 0 <= yy < 224:
                    canvas[yy, xx] = (*rgb3(pce_color_to_md(colors[336 + index])), 255)
    return canvas, pieces, [rgb3(pce_color_to_md(c)) for c in colors[336:352]]


def normalized(image):
    return np.rint(np.array(image.convert('RGB')).astype(float) * 7 / 255).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('source', 'target', 'assets', 'report'):
        parser.add_argument('--' + arg, type=Path, required=True)
    parser.add_argument('--updates', type=int, nargs='+', default=list(range(318, 364)))
    args = parser.parse_args()
    source_trace = json.loads((args.source / 'trace.json').read_text())
    target_trace = json.loads((args.target / 'trace.json').read_text())
    targets = target_trace['frames']
    manifest = json.loads((args.assets / 'manifest.json').read_text())
    assets = {}
    for name, entry in manifest['files'].items():
        assets[name] = (args.assets / name).read_bytes()
        assert hashlib.sha256(assets[name]).hexdigest() == entry['sha256']
    root = Path(__file__).resolve().parents[1]
    item_source = (root / 'game/src/city_items_res.s').read_text()
    item_words = [int(word, 16) for line in item_source.splitlines() if line.startswith('.long ')
                  for word in re.findall(r'0x[0-9a-fA-F]+', line)]
    items = struct.pack(f'>{len(item_words)}I', *item_words)
    ram_all = (args.source / 'base-ram.bin').read_bytes()
    rows = []
    sheet = Image.new('RGB', (512, len(args.updates) * 104), '#15151a')
    draw = ImageDraw.Draw(sheet)
    for sheet_row, update in enumerate(args.updates):
        raw = decompress(args.source / f'frame-{update:04d}.state.gz')
        assert hashlib.sha256(raw).hexdigest() == source_trace['frames'][update]['state_sha256']
        source = parse_sections(raw)
        ram = source['MAIN']['BaseRAM'][2]
        timer, phase = ram[0x4eb], ram[0x2d0]
        matches = [r for r in targets if r['frame'] == target_trace['route_start'] + update - 1]
        assert len(matches) == 1, (update, len(matches))
        target = matches[0]
        assert target['hurt_timer'] == timer, (update, timer, target['hurt_timer'])
        frame = target['frame'] + 1
        vram, palette, sat = gx_video((args.target / f'state_{frame:04d}.bin').read_bytes())
        # The live pickup also uses palette line 3 (tile 1260). Select the
        # verified player banks, not every sprite sharing the player palette.
        player = [s for s in sat if (s['attr'] >> 13) & 3 == 3
                  and 837 <= (s['attr'] & 2047) < 1253]
        assert player and len(player) <= 3, (update, player)
        expected, source_sat, source_palette = native_player(source)
        actual = render_md_player(vram, palette, player, len(player))
        mask = expected[:, :, 3] != 0
        source_image = Image.open(args.source / f'frame-{update+1:04d}.ppm').convert('RGB')
        target_image = Image.open(args.target / f'frame_{frame:04d}.png').convert('RGB')
        assert source_image.size == (256, 243) and target_image.size == (320, 224)
        source_rgb = normalized(source_image)[3:227]
        target_rgb = normalized(target_image)[:, :256]
        hidden = not bool(mask.any())
        clock_hidden = bool(ram_all[(update - 1)*8192 + 0x4eb] and not phase & 2)
        changed = [997 + i for i in range(len(assets['stage1a_action_sprites.bin']) // 32)
                   if vram[(997+i)*32:(998+i)*32] != assets['stage1a_action_sprites.bin'][i*32:(i+1)*32]]
        row = {
            'source_update': update, 'source_video_frame': update + 1,
            'target_ram_frame': target['frame'], 'target_video_frame': frame,
            'hurt_timer': timer, 'source_phase': phase,
            'target_phase': target.get('stage1a_room3_visual_phase'),
            'source_hidden': hidden, 'source_hidden_matches_clock': hidden == clock_hidden,
            'target_hidden': not bool(actual[:, :, 3].any()),
            'target_hidden_flag': target.get('stage1a_room3_player_hidden'),
            'phase_matches': phase & 3 == target.get('stage1a_room3_visual_phase', -1) & 3,
            'player_pixels': int(mask.sum()),
            'sprite_rgba_mismatches': int(np.any(actual != expected, axis=2).sum()),
            'source_video_mismatches': int(np.any(source_rgb[mask] != expected[:, :, :3][mask], axis=1).sum()),
            'target_video_mismatches': int(np.any(target_rgb[mask] != expected[:, :, :3][mask], axis=1).sum()),
            'palette_matches': palette[48:64] == source_palette,
            'changed_action_tiles': changed,
            'walk_bank_matches': vram[837*32:997*32] == assets['stage1a_room3_walk_tiles.bin'],
            'item_bank_matches': vram[1253*32:1253*32+len(items)] == items,
            'source_sat': source_sat, 'target_player_sat': player,
        }
        row['passed'] = (not row['sprite_rgba_mismatches'] and not row['source_video_mismatches']
                         and not row['target_video_mismatches'] and row['phase_matches']
                         and row['source_hidden_matches_clock'] and row['palette_matches']
                         and not changed and row['item_bank_matches'] and row['walk_bank_matches']
                         and bool(row['target_hidden_flag']) == hidden == row['target_hidden'])
        rows.append(row)
        top = sheet_row * 104
        draw.text((2, top), f'PCE {update+1} / GX {frame} | timer {timer} | hidden {hidden}', fill='white')
        views = (source_image.crop((0, 3, 256, 227)),
                 Image.fromarray((expected[:, :, :3].astype(float)*255/7).astype(np.uint8)),
                 Image.fromarray((actual[:, :, :3].astype(float)*255/7).astype(np.uint8)), target_image)
        for column, view in enumerate(views):
            sheet.paste(view.crop((80, 136, 208, 224)), (column*128, top+16))
    result = {
        'scope': 'Native PCE and GX armor masks, visibility, 3-bit palette and opaque player video pixels.',
        'limits': 'Area-4 contact fixture. No full-scene, whole-stage, native attack/dash or audio identity claim.',
        'source': str(args.source), 'target': str(args.target), 'assets_manifest': manifest,
        'source_video_y_offset': 3, 'sat_video_delay': 1,
        'frames_checked': len(rows), 'frames_passed': sum(r['passed'] for r in rows),
        'hidden_frames': sum(r['source_hidden'] for r in rows),
        'opaque_player_pixels': sum(r['player_pixels'] for r in rows), 'frames': rows,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2)+'\n')
    sheet.save(args.report.with_suffix('.png'))
    print(json.dumps({k:v for k,v in result.items() if k not in ('frames','assets_manifest')}))
    print('failed:', [(r['source_update'], r['sprite_rgba_mismatches'], r['source_video_mismatches'],
                       r['target_video_mismatches'], r['source_phase'], r['target_phase']) for r in rows if not r['passed']])
    assert result['frames_passed'] == len(args.updates), 'native player comparison failed; see report'


if __name__ == '__main__':
    main()
