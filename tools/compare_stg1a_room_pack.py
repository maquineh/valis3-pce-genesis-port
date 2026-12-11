#!/usr/bin/env python3
"""Compare packed STG1A room maps pixel by pixel with the PCE runtime BATs."""
import argparse
import json
import struct
from pathlib import Path

from PIL import Image, ImageDraw

from pack_stage_state import ROOT, load
from pce2md import pce_color_to_md
from pce_gfx import bg_tile_pixels, vce_word_to_rgb
from render_pce_state import render_background


STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
ROOM_DIR = ROOT / 'build/stg1a-review-20261203/runtime-rooms'
GFX = ROOT / 'game/res/gfx'
OUT = ROOT / 'build/stg1a-review-20261203/room-pack-comparison'
BG_ROW, BG_COLS, BG_ROWS = 7, 40, 32
HUD_ROW, HUD_COLS, HUD_ROWS = 50, 40, 4


def tile_rows(pce_vram, tile):
    start = (tile * 32) & 0xFFFF
    return bg_tile_pixels(pce_vram[start:start + 32])


def md_rgb(word):
    return tuple(((word >> shift) & 7) * 255 // 7
                 for shift in (1, 5, 9))


def verify_map(pce_vram, pce_bat, md_tiles, md_map, md_palette,
               cram_words, width, height, row_offset):
    cells = struct.unpack(f'>{width * height}H', md_map)
    pixels = 0
    bad = 0
    rendered = Image.new('RGB', (width * 8, height * 8))
    out = rendered.load()
    for cy in range(height):
        for cx in range(width):
            source = pce_bat[((row_offset + cy) & 63) * 64 + cx]
            source_tile, source_pal = source & 0x0FFF, source >> 12
            target = cells[cy * width + cx]
            target_tile, target_pal = target & 0x07FF, (target >> 13) & 3
            if target & 0x1800:
                raise ValueError('room maps unexpectedly use tile flips or priority')
            src_pixels = tile_rows(pce_vram, source_tile)
            start = target_tile * 32
            target_tile_bytes = md_tiles[start:start + 32]
            if len(target_tile_bytes) != 32:
                raise ValueError(f'Mega Drive tile {target_tile} is outside the atlas')
            for py in range(8):
                for px in range(8):
                    source_index = src_pixels[py][px]
                    target_byte = target_tile_bytes[py * 4 + px // 2]
                    target_index = target_byte >> 4 if px % 2 == 0 else target_byte & 15
                    expected = (0 if source_index == 0 else
                                pce_color_to_md(cram_words[source_pal * 16 + source_index]))
                    actual = md_palette[target_pal * 16 + target_index]
                    if actual != expected:
                        bad += 1
                    pixels += 1
                    out[cx * 8 + px, cy * 8 + py] = md_rgb(actual)
    return rendered, pixels, bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--room-dir', type=Path, default=ROOM_DIR)
    parser.add_argument('--gfx-dir', type=Path, default=GFX)
    parser.add_argument('--out-dir', type=Path, default=OUT)
    args = parser.parse_args()
    state = load(args.state)
    cram_words = struct.unpack('<256H', state['CDRAM'][0xA264:0xA264 + 512])
    static_bat = struct.unpack('<4096H', state['VRAM'][:0x2000])
    md_tiles = (args.gfx_dir / 'stage1a_state_tiles.bin').read_bytes()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    sheet = Image.new('RGB', (640, 4 * 248), (16, 16, 20))
    draw = ImageDraw.Draw(sheet)

    for room in range(4):
        pce_vram = (args.room_dir / f'room{room}.vram.bin').read_bytes()
        pce_bat = struct.unpack('<4096H', pce_vram[:0x2000])
        md_map = (args.gfx_dir / f'stage1a_room{room}_map.bin').read_bytes()
        md_pal_raw = (args.gfx_dir / f'stage1a_room{room}_pal.bin').read_bytes()
        if len(md_pal_raw) != 130 or md_pal_raw[:2] != bytes((0, 63)):
            raise ValueError(f'room {room}: malformed 64-color palette resource')
        md_palette = struct.unpack('>64H', md_pal_raw[2:])
        md_image, map_pixels, map_bad = verify_map(
            pce_vram, pce_bat, md_tiles, md_map, md_palette, cram_words,
            BG_COLS, BG_ROWS, BG_ROW)

        hud_map = (args.gfx_dir / f'stage1a_room{room}_hud.bin').read_bytes()
        _, hud_pixels, hud_bad = verify_map(
            pce_vram, static_bat, md_tiles, hud_map, md_palette, cram_words,
            HUD_COLS, HUD_ROWS, HUD_ROW)

        source_image, _ = render_background(
            pce_vram,
            [vce_word_to_rgb(value) for value in cram_words],
            0, 56)
        source_crop = source_image.crop((0, 0, 256, 224))
        md_crop = md_image.crop((0, 0, 256, 224))
        source_crop.save(args.out_dir / f'room{room}-pce-256x224.png')
        md_image.save(args.out_dir / f'room{room}-md-320x256-map.png')
        row_y = room * 248
        sheet.paste(source_crop, (0, row_y + 16))
        sheet.paste(md_crop, (320, row_y + 16))
        draw.text((8, row_y + 2), f'Area {room}: PCE runtime | Mega Drive crop',
                  fill=(235, 235, 235))
        records.append({
            'room': room,
            'pce_compare_view': '256x224, runtime VDC scroll (0,56)',
            'md_target_view': '320x240, BAT crop row 7, column 0',
            'playfield_pixels': map_pixels,
            'playfield_color_mismatches': map_bad,
            'hud_pixels': hud_pixels,
            'hud_color_mismatches': hud_bad,
            'source_background_palette': 'CDRAM+$A264',
        })

    if any(r['playfield_color_mismatches'] or r['hud_color_mismatches']
           for r in records):
        status = 'mismatch'
    else:
        status = 'exact'
    result = {'status': status, 'rooms': records,
              'atlas_tiles': len(md_tiles) // 32,
              'vdp_tiles_with_player_and_blank': len(md_tiles) // 32 + 4 * 48 + 1}
    sheet.save(args.out_dir / 'room-montage.png')
    (args.out_dir / 'report.json').write_text(
        json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    if status != 'exact':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
