#!/usr/bin/env python3
"""Compare native action timing, player/weapon geometry and both emulator videos.

Native RGB differences are reported separately from the declared weapon palette
conversion. A converted-pixel pass never means lossless native color parity.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from compare_stg1a_damage import gx_video, render_md_player, rgb3
from compare_stg1a_native_player import normalized
from pack_stg1a_event_objects_md import color_map
from pce2md import pce_color_to_md
from pce_state import decompress, parse_sections
from render_pce_state import decode_sprite


def source_sprites(state, palettes, converted=False):
    colors = struct.unpack('<512H', state['VCE']['color_table'][2])
    target_colors = [pce_color_to_md(c) for c in colors[336:352]]
    pieces, canvas = [], np.zeros((224, 256, 4), dtype=np.uint8)
    for slot, (y, x, pattern, attr) in enumerate(struct.iter_unpack('<4H', state['VDC']['SAT'][2])):
        palette = attr & 15
        if palette not in palettes:
            continue
        assert (640 <= pattern < 864 if palette == 5 else 864 <= pattern <= 872)
        pixels = decode_sprite(state['VDC']['VRAM'][2], pattern, attr, high_byte_first=True)
        xx, yy = (x & 1023) - 32, (y & 1023) - 64
        if yy >= 224 or yy + len(pixels) <= 0 or xx >= 256 or xx + len(pixels[0]) <= 0:
            continue
        pieces.append({'slot': slot, 'x': xx, 'y': yy, 'pattern': pattern, 'attr': attr,
                       'width': len(pixels[0]), 'height': len(pixels)})
    for piece in reversed(pieces):
        palette = piece['attr'] & 15
        source_colors = [pce_color_to_md(c) for c in colors[256+palette*16:272+palette*16]]
        mapping = color_map(source_colors, target_colors * 4, [0]+[1]*15)[3]
        pixels = decode_sprite(state['VDC']['VRAM'][2], piece['pattern'], piece['attr'], high_byte_first=True)
        for y, row in enumerate(pixels):
            for x, index in enumerate(row):
                xx, yy = piece['x'] + x, piece['y'] + y
                if index and 0 <= xx < 256 and 0 <= yy < 224:
                    color = target_colors[mapping[index]] if converted else source_colors[index]
                    canvas[yy, xx] = (*rgb3(color), 255)
    return canvas, pieces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'target', 'assets', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--updates', type=int, nargs='+')
    parser.add_argument('--posture-assets', type=Path)
    args = parser.parse_args()
    source_trace = json.loads((args.source / 'trace.json').read_text())
    target_trace = json.loads((args.target / 'trace.json').read_text())
    assert source_trace['input'] == target_trace['input']
    assert source_trace['source_state_sha256'] == target_trace['source_state_sha256']
    manifest = json.loads((args.assets / 'manifest.json').read_text())
    assets = {name: (args.assets / name).read_bytes() for name in manifest['files']}
    assert all(hashlib.sha256(data).hexdigest() == manifest['files'][name]['sha256'] for name, data in assets.items())
    postures, posture_base, posture_end = None, 0, 0
    if args.posture_assets:
        posture_manifest = json.loads((args.posture_assets / 'manifest.json').read_text())
        postures = (args.posture_assets / 'stage1a_native_postures.bin').read_bytes()
        assert hashlib.sha256(postures).hexdigest() == posture_manifest['files']['stage1a_native_postures.bin']['sha256']
        posture_base = posture_manifest['tile_base']
        posture_end = posture_base + posture_manifest['tile_count']
        assert posture_base == 644 and len(postures) == (posture_end-posture_base)*32 and posture_end <= 836
    targets = {r['source_update']: r for r in target_trace['frames']}
    updates = args.updates or list(range(1, source_trace['frames'][-1]['frame']))
    rows, examples = [], []
    for update in updates:
        raw = decompress(args.source / f'frame-{update:04d}.state.gz')
        assert hashlib.sha256(raw).hexdigest() == source_trace['frames'][update]['state_sha256']
        state = parse_sections(raw)
        ram = state['MAIN']['BaseRAM'][2]
        row = targets[update]
        frame = row['frame'] + 1
        gx_raw = (args.target / f'state_{frame:04d}.bin').read_bytes()
        assert hashlib.sha256(gx_raw).hexdigest() == targets[update+1]['state_sha256']
        vram, palette, sat = gx_video(gx_raw)
        sprites = [s for s in sat if (837 <= (s['attr'] & 2047) < 1253 or
                   posture_base <= (s['attr'] & 2047) < posture_end) and (s['attr'] & 2047) != 1033]
        body = [s for s in sprites if not 997 <= (s['attr'] & 2047) < 1009]
        weapon = [s for s in sprites if 997 <= (s['attr'] & 2047) < 1009]
        native, source_sat = source_sprites(state, (5, 6))
        converted, _ = source_sprites(state, (5, 6), converted=True)
        native_body, _ = source_sprites(state, (5,))
        native_weapon, _ = source_sprites(state, (6,))
        actual = render_md_player(vram, palette, sprites, len(sprites))
        actual_body = render_md_player(vram, palette, body, len(body))
        actual_weapon = render_md_player(vram, palette, weapon, len(weapon))
        source_image = Image.open(args.source / f'frame-{update+1:04d}.ppm').convert('RGB')
        target_image = Image.open(args.target / f'frame_{frame:04d}.png').convert('RGB')
        assert source_image.size == (256, 243) and target_image.size == (320, 224)
        mask = native[:, :, 3] != 0
        source_rgb, target_rgb = normalized(source_image)[3:227], normalized(target_image)[:, :256]
        waves = [slot for slot in range(17) if ram[0xa16+slot]]
        assert len(waves) <= 1
        wave = None
        if waves:
            slot = waves[0]
            wave = {'x_q4': ram[0xdac+slot] + 256*ram[0xddf+slot],
                    'y_q4': ram[0xe12+slot] + 256*ram[0xe45+slot], 'damage': ram[0xa49+slot]}
        camera_y_q4 = ram[0x9e8] + 256*ram[0x9e9]
        wave_matches = bool(wave) == bool(row['wave']['ticks'])
        if wave:
            # PCE positions wrap in signed 12.4 when a shot leaves the left
            # edge; preserve the raw word in the report as well.
            wave['x_signed_q4'] = (wave['x_q4'] ^ 32768) - 32768
            wave_matches &= (wave['x_signed_q4'] // 16 == row['wave']['x'] and
                             (wave['y_q4'] - camera_y_q4) // 16 == row['wave']['y'] and
                             wave['damage'] == row['wave']['damage'])
        result = {'source_update': update, 'target_video_frame': frame,
                  'source_charge': ram[0x390], 'source_dash_timer': ram[0x398],
                  'source_wave': wave, 'target_wave': row['wave'], 'wave_matches': bool(wave_matches),
                  'body_rgba_mismatches': int(np.any(native_body != actual_body, axis=2).sum()),
                  'weapon_mask_mismatches': int((native_weapon[:,:,3] != actual_weapon[:,:,3]).sum()),
                  'native_rgba_mismatches': int(np.any(native != actual, axis=2).sum()),
                  'declared_conversion_pixels': int(np.any(native != converted, axis=2).sum()),
                  'converted_rgba_mismatches': int(np.any(converted != actual, axis=2).sum()),
                  'native_video_mismatches': int(np.any(target_rgb[mask] != native[:,:,:3][mask], axis=1).sum()),
                  'converted_video_mismatches': int(np.any(target_rgb[mask] != converted[:,:,:3][mask], axis=1).sum()),
                  'source_video_mismatches': int(np.any(source_rgb[mask] != native[:,:,:3][mask], axis=1).sum()),
                  'action_bank_matches': vram[997*32:1253*32] == assets['stage1a_action_sprites.bin'],
                  'posture_bank_matches': postures is None or vram[posture_base*32:posture_end*32] == postures,
                  'walk_bank_matches': vram[837*32:997*32] == assets['stage1a_room3_walk_tiles.bin'],
                  'source_sat': source_sat, 'target_sat': sprites}
        result['converted_passed'] = (wave_matches and result['action_bank_matches'] and result['walk_bank_matches'] and result['posture_bank_matches'] and
            not any(result[k] for k in ('body_rgba_mismatches','weapon_mask_mismatches','converted_rgba_mismatches',
                                       'source_video_mismatches','converted_video_mismatches')))
        rows.append(result)
        if update in (1,25,29,32,36,47,50,56,57,73,95,99,103,126,127,144,145,174,175,180,197,198) or args.updates:
            examples.append((update, source_image.crop((0,3,256,227)), target_image.crop((0,0,256,224))))
    report = {'source': str(args.source), 'target': str(args.target), 'input': source_trace['input'],
              'limits': 'Isolated same-input actions, not whole-stage or audio parity. Weapon colors retain explicit conversion loss.',
              'frames_checked': len(rows), 'converted_frames_passed': sum(r['converted_passed'] for r in rows),
              'native_color_exact_frames': sum(not r['native_rgba_mismatches'] for r in rows),
              'conversion_pixels': sum(r['declared_conversion_pixels'] for r in rows), 'frames': rows}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    sheet = Image.new('RGB', (512, len(examples)*104), '#15151a')
    draw = ImageDraw.Draw(sheet)
    for i, (update, src, dst) in enumerate(examples):
        draw.text((2,i*104), f'update {update}: PCE / GX', fill='white')
        sheet.paste(src.crop((0,136,256,224)), (0,i*104+16))
        sheet.paste(dst.crop((0,136,256,224)), (256,i*104+16))
    sheet.save(args.report.with_suffix('.png'))
    print(json.dumps({k:v for k,v in report.items() if k != 'frames'}))
    print('first failures:', [(r['source_update'],r['body_rgba_mismatches'],r['weapon_mask_mismatches'],r['converted_rgba_mismatches'],r['wave_matches']) for r in rows if not r['converted_passed']][:35])
    assert report['converted_frames_passed'] == len(rows), 'action comparison failed; see report'


if __name__ == '__main__':
    main()
