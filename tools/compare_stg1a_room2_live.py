#!/usr/bin/env python3
"""Compare the room-2 switch with a native Mednafen frame and a GPGX capture."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

from PIL import Image, ImageDraw

from compare_stg1a_runtime_capture import comparison_mask
from pce2md import pce_color_to_md
from pce_state import decompress, parse
from render_pce_state import decode_sprite


def sprite_pixels(sat, vram, colors, entries):
    pixels = {}
    for index in entries:
        y, x, pattern, attr = sat[index * 4:index * 4 + 4]
        x, y = (x & 1023) - 32, (y & 1023) - 64
        palette = 256 + (attr & 15) * 16
        for sy, line in enumerate(decode_sprite(vram, pattern, attr, high_byte_first=True)):
            for sx, color in enumerate(line):
                if color and 0 <= x + sx < 256 and 1 <= y + sy < 224:
                    pixels.setdefault((x + sx, y + sy), colors[palette + color])
    return pixels


def source_rgb3(word):
    return (word >> 3 & 7, word >> 6 & 7, word & 7)


def target_rgb3(rgb):
    # The GPGX PNG is RGB565 and maps the brightest MD channel to 238.
    return tuple(min(7, round(channel * 7 / 238)) for channel in rgb)


def background_mask(trace, sprites, min_y):
    mask = comparison_mask(256, 224, trace, min_y)
    for sprite in sprites:
        x, y, width, height = (sprite[k] for k in ('x', 'y', 'width', 'height'))
        for row in range(max(0, y), min(224, y + height)):
            start, end = max(0, x), min(256, x + width)
            if start < end:
                mask[row * 256 + start:row * 256 + end] = b'\x01' * (end - start)
    return mask


def background_comparison(source, target, trace, sprites, min_y=45, exact_rgb3=False):
    mask = background_mask(trace, sprites, min_y)
    def pixels(image):
        raw = image.tobytes()
        return list(zip(raw[::3], raw[1::3], raw[2::3]))
    a, b = pixels(source), pixels(target.crop((0, 0, 256, 224)))
    pairs = Counter((a[i], b[i]) for i, excluded in enumerate(mask) if not excluded)
    if exact_rgb3:
        matched = sum(count for (a_rgb, b_rgb), count in pairs.items()
                      if tuple(channel // 36 for channel in a_rgb) == target_rgb3(b_rgb))
        return {'matching_pixels': matched, 'compared_pixels': sum(pairs.values())}
    mapping = {}
    for (source_rgb, target_rgb), count in pairs.items():
        if source_rgb not in mapping or count > mapping[source_rgb][1]:
            mapping[source_rgb] = (target_rgb, count)
    matched = sum(count for (a_rgb, b_rgb), count in pairs.items() if mapping[a_rgb][0] == b_rgb)
    return {'matching_pixels': matched, 'compared_pixels': sum(pairs.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('pce-state', 'pce-image', 'pce-trace', 'pce-frames',
                 'runtime-report', 'palette', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--pce-vram', type=Path,
                        help='synthetic update-608 VRAM snapshot for sprite-pattern alignment')
    parser.add_argument('--native-frames', type=Path,
                        help='compare native movie frames 1461–1464 with the scrolling map')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)

    state = parse(decompress(args.pce_state))
    sat = struct.unpack('<256H', state['SAT'][2])
    colors = struct.unpack('<512H', state['color_table'][2])
    static_colors = struct.unpack('<512H', state['CDRAM'][2][0xA264:0xA664])
    vram = state['VRAM'][2]
    trace = json.loads(args.pce_trace.read_text(encoding='utf-8'))['traces']
    source_sat = {(s['y_raw'], s['x_raw'], s['pattern'], s['attributes'])
                  for s in trace[608]['source_sat']}
    native_sat = {tuple(sat[i:i + 4]) for i in range(0, 256, 4)}
    if len(source_sat) != 9 or not source_sat.issubset(native_sat):
        raise AssertionError('native SAT does not match the selected source update')
    rows = json.loads(args.runtime_report.read_text(encoding='utf-8'))['frames']
    target_row = next(row for row in rows if row['tick'] == 609)
    source = Image.open(args.pce_image).convert('RGB')
    target = Image.open(target_row['image']).convert('RGB')
    if source.size != (256, 232) or target.size != (320, 224):
        raise ValueError(f'unexpected source/target dimensions: {source.size}, {target.size}')
    md_palette = struct.unpack('>64H', args.palette.read_bytes()[2:])
    md_opaque_colors = {word for i, word in enumerate(md_palette) if i % 16}

    result = {'source_sat_matches': len(source_sat),
              'source_vce_vs_program_table': {
                  'background_equal': sum(a == b for a, b in zip(colors[:256], static_colors[:256])),
                  'sprites_equal': sum(a == b for a, b in zip(colors[256:], static_colors[256:])),
                  'entries_per_group': 256},
              'native_image_y_offset': -1, 'target_frame': target_row['frame'],
              'target_tick': target_row['tick'], 'actor_groups': {}, 'background': []}
    if args.pce_vram:
        synthetic_vram = args.pce_vram.read_bytes()
        if len(synthetic_vram) != len(vram):
            raise ValueError('synthetic and native VRAM dumps have different sizes')
        matched = compared = 0
        for i in range(9):
            pattern, attr = sat[i * 4 + 2:i * 4 + 4]
            native_sprite = decode_sprite(vram, pattern, attr, high_byte_first=True)
            synthetic_sprite = decode_sprite(synthetic_vram, pattern, attr, high_byte_first=True)
            for native_line, synthetic_line in zip(native_sprite, synthetic_sprite):
                compared += len(native_line)
                matched += sum(a == b for a, b in zip(native_line, synthetic_line))
        if matched != compared:
            raise AssertionError('native and synthetic source sprite patterns differ')
        result['source_sprite_indices'] = {'matching_pixels': matched, 'compared_pixels': compared}
    diff = Image.new('RGB', (192, 109), (30, 30, 30))
    diff_pixels = diff.load()
    for label, entries in (('sat_0_3_palette_5', range(4)), ('sat_4_8_palette_0', range(4, 9))):
        pixels = sprite_pixels(sat, vram, colors, entries)
        mismatches, missing_colors, wrong_lines = Counter(), Counter(), Counter()
        native_match = target_match = 0
        for (x, y), color in pixels.items():
            expected = source_rgb3(color)
            native_match += source.getpixel((x, y - 1)) == tuple(v * 36 for v in expected)
            actual = target_rgb3(target.getpixel((x, y)))
            if expected == actual:
                target_match += 1
            else:
                mismatches[(expected, actual)] += 1
                wrong_lines[y] += 1
                if 0 <= x < 192 and 112 <= y < 221:
                    diff_pixels[x, y - 112] = (255, 0, 144)
            if pce_color_to_md(color) not in md_opaque_colors:
                missing_colors[color] += 1
        if native_match != len(pixels):
            raise AssertionError(f'native sprite raster did not match captured VCE/VRAM: {label}')
        overflow_lines = {}
        for y, count in sorted(wrong_lines.items()):
            active = [s for s in target_row['sprites'] if s['y'] <= y < s['y'] + s['height']]
            width = sum(s['width'] for s in active)
            overflow_lines[str(y)] = {'mismatches': count, 'sprites': len(active), 'width': width}
        result['actor_groups'][label] = {
            'native_pixels_verified': native_match, 'target_matching_pixels': target_match,
            'compared_pixels': len(pixels),
            'missing_md_colors': {f'{color:03X}': count for color, count in missing_colors.items()},
            'residual_color_pairs': [{'source_rgb3': a, 'target_rgb3': b, 'pixels': count}
                                     for (a, b), count in mismatches.most_common()],
            'mismatch_scanlines': overflow_lines}

    for update in range(608, 612):
        row = next(r for r in rows if r['tick'] == update + 1)
        original = Image.open(args.pce_frames / f'frame_{update:04d}.png').convert('RGB')
        observed = Image.open(row['image']).convert('RGB')
        metrics = background_comparison(original, observed, trace[update], row['sprites'])
        result['background'].append({'source_update': update, 'target_frame': row['frame'], **metrics})
        if not args.native_frames and metrics['matching_pixels'] != metrics['compared_pixels']:
            raise AssertionError(f'background mismatch at source update {update}: {metrics}')

    native_aligned = Image.new('RGB', (256, 224))
    native_aligned.paste(source, (0, 1))
    result['native_background'] = background_comparison(
        native_aligned, target, trace[608], target_row['sprites'])

    if args.native_frames:
        result['native_background_sequence'] = []
        for update in range(608, 612):
            row = next(r for r in rows if r['tick'] == update + 1)
            native_frame = update + 853
            original = Image.open(args.native_frames / f'frame_{native_frame:04d}.png').convert('RGB')
            aligned = Image.new('RGB', (256, 224))
            aligned.paste(original, (0, 1))
            observed = Image.open(row['image']).convert('RGB')
            metrics = background_comparison(aligned, observed, trace[update],
                                            row['sprites'], min_y=49, exact_rgb3=True)
            result['native_background_sequence'].append({
                'source_update': update, 'native_frame': native_frame,
                'target_frame': row['frame'], **metrics})

        mask = background_mask(trace[608], target_row['sprites'], 49)
        target_crop = target.crop((0, 0, 256, 224))
        diff_bg = Image.new('RGB', (256, 224), (0, 0, 0))
        for y in range(224):
            for x in range(256):
                if mask[y * 256 + x]:
                    diff_bg.putpixel((x, y), (70, 70, 70))
                elif (tuple(c // 36 for c in native_aligned.getpixel((x, y))) !=
                      target_rgb3(target_crop.getpixel((x, y)))):
                    diff_bg.putpixel((x, y), (255, 0, 144))
        bg_panel = Image.new('RGB', (768, 248), (18, 18, 18))
        draw_bg = ImageDraw.Draw(bg_panel)
        for column, (label, image) in enumerate((('Mednafen 1461', native_aligned),
                                                   ('Mega CD', target_crop),
                                                   ('Diferencas; cinza = excluido', diff_bg))):
            draw_bg.text((column * 256 + 4, 5), label, fill='white')
            bg_panel.paste(image, (column * 256, 24))
        bg_panel.save(args.output / 'comparacao-fundo.png')

    # Crops are aligned using the one-line native raster offset determined above.
    panel = Image.new('RGB', (1152, 270), (18, 18, 18))
    draw = ImageDraw.Draw(panel)
    for column, (label, image) in enumerate((
            (f'Mednafen: {args.pce_image.stem}', source.crop((0, 111, 192, 220))),
            (f'Mega CD: quadro {target_row["frame"]}', target.crop((0, 112, 192, 221))),
            ('Diferencas nos sprites', diff))):
        panel.paste(image.resize((384, 218), Image.Resampling.NEAREST), (column * 384, 25))
        draw.text((column * 384 + 4, 5), label, fill='white')
    panel.save(args.output / 'comparacao-atores.png')
    result['native_state_sha256'] = sha256(args.pce_state.read_bytes()).hexdigest()
    result['native_frame_sha256'] = sha256(args.pce_image.read_bytes()).hexdigest()
    result['target_report_sha256'] = sha256(args.runtime_report.read_bytes()).hexdigest()
    (args.output / 'report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    for name, values in result['actor_groups'].items():
        print(f"{name}: {values['target_matching_pixels']}/{values['compared_pixels']} target pixels")
    if args.native_frames:
        for row in result['native_background_sequence']:
            print(f"native background {row['native_frame']}: {row['matching_pixels']}/{row['compared_pixels']}")
        if any(row['matching_pixels'] != row['compared_pixels']
               for row in result['native_background_sequence']):
            raise AssertionError('native background differs on an eligible pixel')
        if any(row['target_matching_pixels'] != row['compared_pixels']
               for row in result['actor_groups'].values()):
            raise AssertionError('target actor differs from the native source')
        print('PASS: native actor pixels and four masked native backgrounds')
    else:
        print('PASS: native sprite raster and all four masked background comparisons')


if __name__ == '__main__':
    main()
