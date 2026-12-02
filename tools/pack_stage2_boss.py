#!/usr/bin/env python3
"""Pack the complete STG2C boss pose and flame from the supplied .mc3 state."""
import argparse
import struct
from pathlib import Path

from PIL import Image

from extract_state import find_var, load
from pack_stage_state import OUT, ROOT, STEM, component_pixels, pack_sprite
from pce2md import pce_color_to_md
from pce_gfx import vce_word_to_rgb

STATE = ROOT / 'states' / (STEM + '.mc3')
PREVIEW = ROOT / 'build/gfx/stage2_boss_preview.png'


def captured_actor(vram, sat, colors, slots, width, height):
    entries = [struct.unpack_from('<4H', sat, slot * 8) for slot in slots]
    left = min(x for y, x, pattern, attr in entries)
    top = min(y for y, x, pattern, attr in entries)
    parts = [(x - left, y - top, pattern, attr) for y, x, pattern, attr in entries]
    bank, = {attr & 15 for y, x, pattern, attr in entries}
    start = 256 + 16 * bank
    return component_pixels(vram, parts, width, height), colors[start:start + 16]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--preview', type=Path, default=PREVIEW)
    args = parser.parse_args()

    state = load(STATE)
    vram, sat = find_var(state, b'VRAM'), find_var(state, b'SAT')
    colors = struct.unpack('<512H', find_var(state, b'color_table'))
    boss, boss_colors = captured_actor(vram, sat, colors, (2, 3, 4, 5), 48, 64)
    fire, fire_colors = captured_actor(vram, sat, colors, (6,), 16, 16)

    # Only transparent corridor pixels use lines 1 and 3. The flame's five
    # opaque indices (11..15) are already unused on corridor line 2.
    palette = list(struct.unpack('>64H', (OUT / 'stage2c_b_state_pal.bin').read_bytes()))
    palette[17:32] = map(pce_color_to_md, boss_colors[1:])
    if any(0 < index < 11 for row in fire for index in row):
        raise ValueError('fire uses indices reserved for the corridor')
    palette[43:48] = map(pce_color_to_md, fire_colors[11:])
    player_palette = (OUT / 'stage2_state_pal.bin').read_bytes()
    palette[48:64] = struct.unpack_from('>16H', player_palette, 3 * 32)

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'stage2_boss_tiles.bin').write_bytes(pack_sprite(boss))
    (args.output / 'stage2_boss_fire_tiles.bin').write_bytes(pack_sprite(fire))
    (args.output / 'stage2_boss_pal.bin').write_bytes(struct.pack('>64H', *palette))

    preview = Image.new('RGB', (48 + 8 + 16, 64), (20, 20, 24))
    for pixels, line, left in ((boss, boss_colors, 0), (fire, fire_colors, 56)):
        for y, row in enumerate(pixels):
            for x, index in enumerate(row):
                if index:
                    preview.putpixel((left + x, y), vce_word_to_rgb(line[index]))
    args.preview.parent.mkdir(parents=True, exist_ok=True)
    size = (preview.width * 6, preview.height * 6)
    preview.resize(size, Image.Resampling.NEAREST).save(args.preview)
    print('Packed STG2C boss 48x64 (48 tiles), flame 16x16 (4 tiles) and arena palette.')


if __name__ == '__main__':
    main()
