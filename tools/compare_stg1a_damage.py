#!/usr/bin/env python3
"""Compare all 46 PCE damage poses against actual GX SAT/VRAM/CRAM and video."""
import argparse
import json
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pce2md import pce_color_to_md
from render_pce_state import decode_sprite

ROOT = Path(__file__).resolve().parents[1]


def rgb3(word):
    return tuple((word >> shift) & 7 for shift in (1, 5, 9))


def gx_video(state):
    assert state[:16] == b'GENPLUS-GX 1.7.6', 'unsupported GX serialization'
    vram = bytearray(state[0x12425:0x22425])
    vram[0::2], vram[1::2] = vram[1::2], vram[0::2]
    packed = struct.unpack_from('<64H', state, 0x22425)
    palette = [(v & 7, (v >> 3) & 7, (v >> 6) & 7) for v in packed]
    regs = state[0x22525:0x22545]
    sat_base = (regs[5] & 0x7e) << 9
    sat, slot = [], 0
    for _ in range(80):
        y, size_link, attr, x = struct.unpack_from('>4H', vram, sat_base + slot * 8)
        sat.append({'slot': slot, 'x': (x & 511) - 128, 'y': (y & 511) - 128,
                    'width': ((size_link >> 10 & 3) + 1) * 8,
                    'height': ((size_link >> 8 & 3) + 1) * 8, 'attr': attr})
        slot = size_link & 127
        if not slot:
            break
    return vram, palette, sat


def render_md_player(vram, palette, sat, count):
    result = np.zeros((224, 256, 4), dtype=np.uint8)
    for sprite in reversed(sat[:count]):
        attr, width, height = sprite['attr'], sprite['width'], sprite['height']
        for y in range(height):
            for x in range(width):
                sx = width - x - 1 if attr & 0x800 else x
                sy = height - y - 1 if attr & 0x1000 else y
                tile = (attr & 2047) + (sx // 8) * (height // 8) + sy // 8
                data = vram[tile * 32 + (sy % 8) * 4 + (sx % 8) // 2]
                index = data & 15 if sx & 1 else data >> 4
                xx, yy = sprite['x'] + x, sprite['y'] + y
                if index and 0 <= xx < 256 and 0 <= yy < 224:
                    result[yy, xx] = (*palette[((attr >> 13) & 3) * 16 + index], 255)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    sources = json.loads((args.source / 'trace.json').read_text())['traces']
    target = json.loads((args.target / 'trace.json').read_text())
    targets = target if isinstance(target, list) else target['frames']
    for row in targets:
        if 'hurt_timer' not in row:
            row['hurt_timer'] = row['enemy_bytes'][5]
    assets = (ROOT / 'game/res/gfx/stage1a_action_sprites.bin').read_bytes()
    # The campaign links city_items_res.s into IPX, independently of the
    # captured glyph resource used by the other build.
    item_source = (ROOT / 'game/src/city_items_res.s').read_text()
    item_words = [int(word, 16) for line in item_source.splitlines()
                  if line.startswith('.long ') for word in re.findall(r'0x[0-9a-fA-F]+', line)]
    items = struct.pack(f'>{len(item_words)}I', *item_words)
    report = []
    sheet = Image.new('RGB', (3 * 128, 46 * 100), '#15151a')
    draw = ImageDraw.Draw(sheet)
    for update in range(318, 364):
        source = sources[update - 1]
        timer = source['player_damage_timer']
        target_row = next(row for row in targets if row['hurt_timer'] == timer)
        frame = target_row['frame']
        # RAM advances before the BIOS publishes the queued SAT at VBlank.
        # Compare the SAT serialized alongside the following video frame.
        vram, palette, sat = gx_video((args.target / f'state_{frame + 1:04d}.bin').read_bytes())
        pce_vram = (args.source / f'vram_{update:04d}.bin').read_bytes()
        cram = struct.unpack('<512H', (args.source / f'cram_{update:04d}.bin').read_bytes())
        pieces = [s for s in source['source_sat'] if (s['attributes'] & 15) == 5]
        expected = np.zeros((224, 256, 4), dtype=np.uint8)
        for piece in reversed(pieces):
            pixels = decode_sprite(pce_vram, piece['pattern'], piece['attributes'], high_byte_first=True)
            for y, row in enumerate(pixels):
                for x, index in enumerate(row):
                    xx, yy = piece['screen_x'] + x, piece['screen_y'] + y
                    if index and 0 <= xx < 256 and 0 <= yy < 224:
                        expected[yy, xx] = (*rgb3(pce_color_to_md(cram[336 + index])), 255)
        actual = render_md_player(vram, palette, sat, len(pieces))
        mask = expected[:, :, 3] != 0
        shot = np.array(Image.open(args.target / f'frame_{frame + 1:04d}.png').convert('RGB'))[:, :256]
        normalized = np.rint(shot.astype(float) * 7 / 255).astype(np.uint8)
        changed = [997 + i for i in range(len(assets) // 32)
                   if vram[(997 + i) * 32:(998 + i) * 32] != assets[i * 32:(i + 1) * 32]]
        row = {'source_update': update, 'target_state_frame': frame, 'target_video_frame': frame + 1,
               'hurt_timer': timer, 'source_player_pixels': int(mask.sum()),
               'sprite_rgba_mismatches': int(np.any(actual != expected, axis=2).sum()),
               'video_player_mismatches': int(np.any(normalized[mask] != expected[:, :, :3][mask], axis=1).sum()),
               'item_bank_matches': vram[1253 * 32:1253 * 32 + len(items)] == items,
               'old_item_location_matches': vram[1216 * 32:1216 * 32 + len(items)] == items,
               'changed_action_tiles': changed, 'source_sat': pieces, 'target_sat': sat}
        report.append(row)
        for column, array in enumerate((expected, actual)):
            rgb = (array[:, :, :3].astype(float) * 255 / 7).astype(np.uint8)
            sheet.paste(Image.fromarray(rgb).crop((96, 136, 224, 224)), (column * 128, (update - 318) * 100 + 12))
        sheet.paste(Image.fromarray(shot).crop((96, 136, 224, 224)), (256, (update - 318) * 100 + 12))
        draw.text((2, (update - 318) * 100), f'PCE {update} / GX {frame+1}', fill='white')
    result = {'scope': 'Player damage masks, sprite order and native 3-bit color; synthetic PCE source, actual GX video.',
              'frames': report, 'player_pixels': sum(row['source_player_pixels'] for row in report),
              'exact_sprite_frames': sum(row['sprite_rgba_mismatches'] == 0 for row in report),
              'exact_video_frames': sum(row['video_player_mismatches'] == 0 for row in report)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    sheet.save(args.report.with_suffix('.png'))
    print(json.dumps({k: v for k, v in result.items() if k != 'frames'}))
    print('mismatches:', [(r['source_update'], r['sprite_rgba_mismatches'], r['video_player_mismatches'])
                          for r in report if r['sprite_rgba_mismatches'] or r['video_player_mismatches']])
    assert all(not row['changed_action_tiles'] for row in report), 'live VRAM overwrote action assets'
    assert all(row['item_bank_matches'] for row in report), 'item bank was not loaded at the reserved address'
    assert result['exact_sprite_frames'] == result['exact_video_frames'] == 46


if __name__ == '__main__':
    main()
