"""Build SGDK scene resources from the PCE's captured BAT, SAT, VRAM and VCE."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import struct

from pce2md import pce_color_to_md, pce_tile_to_md
from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance as R, track2_payload


ROOT = Path(__file__).resolve().parents[1]
STATE = 'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48'
# Track numbers refer to the source PCE disc, not the authored Sega CD disc.
SCENES = (
    ('stage2_state', 'STG2A', STATE + '.mc0', 40),
    ('stage2a2_state', 'STG2A', 'states/' + STATE + '.mc1', 42),
    ('stage2b_state', 'STG2B', STATE + '.mc2', 44),
    ('stage2c_state', 'STG2C', 'states/' + STATE + '.mc2', 47),
    ('stage3a_state', 'STG3A', 'states/' + STATE + '.mc4', 38),
    ('stage4a_state', 'STG4A', 'states/' + STATE + '.mc9', 52),
    ('stage1a_state', 'STG1A', 'states/' + STATE + '.stg1a.mc1', 38),
)
WIDTH, HEIGHT = 256, 184
# Playfield starts on preview scanline 48. BAT(BXR, BYR+1) was matched against
# the embedded Mednafen preview below the status bar across the gameplay states.
PREVIEW_TOP = 48
TRANSPARENT = -1


def background(vram, cram, bx, by):
    @lru_cache(None)
    def pattern(index):
        tile = pce_tile_to_md(vram[index * 32:index * 32 + 32])
        return [(b >> shift) & 15 for b in tile for shift in (4, 0)]

    bat = struct.unpack_from('<4096H', vram)
    tiles = []
    for row in range(0, HEIGHT, 8):
        for col in range(0, WIDTH, 8):
            pixels = []
            for dy in range(8):
                y = (by + row + dy) % 512
                for dx in range(8):
                    x = (bx + col + dx) % 512
                    entry = bat[(y // 8) * 64 + x // 8]
                    value = pattern(entry & 0x7ff)[8 * (y % 8) + x % 8]
                    pixels.append(cram[(entry >> 12) * 16 + value] if value else TRANSPARENT)
            tiles.append(tuple(pixels))
    return tiles


def sprites(sat, vram, cram):
    sprites = []
    for slot, (yword, xword, name, attr) in enumerate(struct.iter_unpack('<4H', sat)):
        x = (xword & 1023) - 32
        y = (yword & 1023) - 64 - PREVIEW_TOP
        width = 32 if attr & 0x100 else 16
        height = (16, 32, 64, 64)[attr >> 12 & 3]
        if x >= WIDTH or x + width <= 0 or y >= HEIGHT or y + height <= 0:
            continue
        # Mednafen huc6270/vdc.cpp FetchSpriteData: bit zero of the SAT
        # pattern word is not a name bit in 4bpp mode. VRAM words are LE.
        base = (name >> 1 & 0x1ff) & ~((width // 16 - 1) | ((height // 16 - 1) << 1))
        rows = []
        for sy in range(height):
            py = height - 1 - sy if attr & 0x8000 else sy
            row = []
            for sx in range(width):
                px = width - 1 - sx if attr & 0x0800 else sx
                index = base + 2 * (py // 16) + px // 16
                plane_row = index * 128 + 2 * (py % 16)
                value = 0
                for plane in range(4):
                    bits = struct.unpack_from('<H', vram, plane_row + plane * 32)[0]
                    value |= ((bits >> (15 - px % 16)) & 1) << plane
                row.append(cram[256 + (attr & 15) * 16 + value] if value else TRANSPARENT)
            rows.append(row)
        # A Mega Drive SAT entry is at most 32 pixels tall.
        for top in range(0, height, 32):
            chunk = rows[top:top + 32]
            if y + top >= HEIGHT or y + top + len(chunk) <= 0:
                continue
            first_row = (height-top-len(chunk) if attr & 0x8000 else top) // 16
            addresses = [(base + (first_row+j)*2+k)*128
                         for j in range(len(chunk)//16) for k in range(width//16)]
            sprites.append(({'slot': slot, 'pattern_word': name, 'attr': attr,
                             'pattern_vram_byte': base * 128, 'x': x, 'y': y + top,
                             'vram_pattern_bytes': addresses,
                             'width': width, 'height': len(chunk)},
                            tuple(v for row in chunk for v in row)))
    return sprites


@lru_cache(None)
def distance(a, b):
    return sum((((a >> n) & 7) - ((b >> n) & 7)) ** 2 for n in (0, 3, 6))


def palette_lines(units):
    """Allocate four transparent + 15-colour lines; quantify any reductions."""
    frequencies = Counter()
    sets = Counter()
    for pixels in units:
        counts = Counter(pixels)
        counts.pop(TRANSPARENT, None)
        frequencies.update(counts)
        if counts:
            sets[frozenset(counts)] += 1
    lines = [set() for _ in range(4)]
    for colours in sorted(sets, key=lambda s: (-len(s), -sets[s], tuple(sorted(s)))):
        if any(colours <= line for line in lines):
            continue
        fit = [line for line in lines if len(line | colours) <= 15]
        if fit:
            min(fit, key=lambda line: (len(colours - line), -len(line))).update(colours)
        else:
            # Keep adding the most used source colours until every line is full.
            line = max(lines, key=lambda line: (len(line & colours), 15-len(line)))
            line.update(sorted(colours-line, key=lambda c: (-frequencies[c], c))[:15-len(line)])
    for line in lines:
        for colour in sorted(frequencies, key=lambda c: (-frequencies[c], c)):
            if len(line) == 15:
                break
            line.add(colour)
    # Refine the four colour lines against actual pixel counts. The source
    # sometimes uses more colours than can coexist in the MD's four lines.
    histograms = []
    for pixels, repeats in Counter(units).items():
        counts = Counter(pixels)
        counts.pop(TRANSPARENT, None)
        histograms.append((counts, repeats))
    for _ in range(12):
        errors = [{c: min(distance(c,v) for v in line) for c in frequencies} for line in lines]
        groups = [Counter() for line in lines]
        for counts, repeats in histograms:
            group = min(range(4), key=lambda i: sum(errors[i][c]*n for c,n in counts.items()))
            groups[group].update({c: n*repeats for c,n in counts.items()})
        improved = False
        for line, counts in zip(lines, groups):
            if not counts:
                continue
            if set(counts) <= line:
                continue
            # A one-colour exchange has a small bounded search space. With
            # fixed tile assignments this step can only reduce colour error.
            best_gain = 0
            for old in sorted(line):
                retained = line - {old}
                baseline = {c: min(distance(c,v) for v in retained) for c in counts}
                old_gain = sum(n*max(0,baseline[c]-distance(c,old)) for c,n in counts.items())
                for new in counts.keys()-line:
                    gain = sum(n*max(0,baseline[c]-distance(c,new)) for c,n in counts.items())-old_gain
                    if gain > best_gain:
                        best_gain, exchange = gain, (old, new)
            if best_gain:
                line.remove(exchange[0])
                line.add(exchange[1])
                improved = True
        if not improved:
            break
    return [sorted(line) for line in lines]


def pack_scene(bg, objects, backdrop):
    lines = palette_lines(bg + [pixels for _, pixels in objects])
    @lru_cache(None)
    def mapping(index, colour):
        if colour == TRANSPARENT:
            return 0, 0
        line = lines[index]
        best = min(range(len(line)), key=lambda i: distance(colour, line[i]))
        return best+1, distance(colour, line[best])

    changed = 0
    @lru_cache(None)
    def convert(pixels):
        counts = Counter(pixels)
        index = min(range(4), key=lambda n: sum(mapping(n, c)[1]*v for c,v in counts.items()))
        substitutions = sum(v for c,v in counts.items() if mapping(index, c)[1])
        return index, bytes(mapping(index, c)[0] for c in pixels), substitutions

    def tile(data):
        return bytes((a << 4) | b for a, b in zip(data[::2], data[1::2]))

    art = bytearray(32)
    known = {bytes(32): 0}
    plane = bytearray()
    for pixels in bg:
        line, indices, count = convert(pixels)
        changed += count
        packed = tile(indices)
        if packed not in known:
            known[packed] = len(art) // 32
            art.extend(packed)
        # High BG wins over low-priority sprites; transparent BG reveals them.
        plane.extend(struct.pack('>H', 0x8000 | line << 13 | known[packed]))
    sat = bytearray()
    for i, (obj, pixels) in enumerate(objects):
        line, indices, count = convert(pixels)
        changed += count
        w, h = obj['width'], obj['height']
        first = len(art) // 32
        for x in range(0,w,8):
            for y in range(0,h,8):
                art.extend(tile(b''.join(indices[j*w+x:j*w+x+8] for j in range(y,y+8))))
        link = i+1 if i+1 < len(objects) else 0
        size = (w//8-1) << 10 | (h//8-1) << 8
        attr = ((obj['attr'] & 0x80) << 8) | (line << 13) | first
        sat.extend(struct.pack('>4H', 128+obj['y'], size | link, attr, 128+obj['x']))
    if len(objects) > 64 or len(art) > 0x10000:
        raise ValueError('Capture exceeds H32 SAT or VRAM capacity')
    pal = b''.join(struct.pack('>16H', *[pce_color_to_md(c) for c in
                   ([backdrop] + line + [0] * (15-len(line)))]) for line in lines)
    return {'maps': plane, 'tiles': art, 'sat': sat or bytes(8), 'pal': pal}, changed


def extract(root, out):
    out.mkdir(exist_ok=True, parents=True)
    index = []
    track2 = track2_payload(root)
    @lru_cache(None)
    def disc_pattern(pattern):
        if not any(pattern):
            return {'blank': True}
        pos = track2.find(pattern)
        if pos < 0:
            return {'source': 'captured VRAM only'}
        return {'track2_user_offset': pos,
                'unique_on_track2': track2.find(pattern, pos+1) < 0}
    for prefix, stage, source, track in SCENES:
        state = decompress(root/source)
        sections = parse_sections(state)
        vdc = {key: val[2] for key,val in sections['VDC'].items()}
        cdram = sections['HuC']['CDRAM'][2]
        if cdram[R.STAGE_NAME_IN_CDRAM:][:6] != stage.encode() + b'\0':
            raise ValueError(f'{source}: unexpected stage in CDRAM')
        reg = lambda key: int.from_bytes(vdc[key], 'little')
        if (reg('MWR') & 0x7c) != 0x50 or (reg('HDR') & 0x7f) != 31:
            raise ValueError(f'{source}: unsupported PCE display geometry')
        cram = list(struct.unpack('<512H', sections['VCE']['color_table'][2]))
        palette_source = 'VCE.color_table'
        if stage == 'STG1A':
            offset = R.STAGE_SECTORS[stage] * 2048 + R.PALETTE
            cram[:256] = struct.unpack_from('<256H', track2, offset)
            palette_source = f'track 2 {stage} user bytes +0x{R.PALETTE:X} (fade reconstruction)'
        cram = [c & 0x1ff for c in cram]
        bx, by = reg('BXR'), reg('BYR')+1
        bg = background(vdc['VRAM'], cram, bx, by)
        objects = sprites(vdc['SAT'], vdc['VRAM'], cram) if reg('CR') & 0x40 else []
        for obj, _ in objects:
            obj['source_patterns'] = [dict(vram_offset=off, **disc_pattern(vdc['VRAM'][off:off+128]))
                                      for off in obj.pop('vram_pattern_bytes')]
        blobs, changed = pack_scene(bg, objects, cram[0])
        metadata = {'source': source, 'decompressed_state_sha256': sha256(state).hexdigest(),
                    'stage': stage, 'pce_audio_track': track, 'palette_source': palette_source,
                    'screen_cols': WIDTH//8, 'screen_rows': HEIGHT//8, 'screens': 1,
                    'tiles': len(blobs['tiles'])//32, 'bg_origin': [bx,by],
                    'palette_substituted_samples': changed,
                    'sat_entries': [obj for obj,_ in objects]}
        for kind, data in blobs.items():
            (out/f'{prefix}_{kind}.bin').write_bytes(data)
        (out/f'{prefix}.json').write_text(json.dumps(metadata, indent=2)+'\n')
        index.append(prefix)
        print(f'{prefix}: {metadata["tiles"]} tiles, {len(objects)} sprites, {changed} colour substitutions')
    (out/'index.json').write_text(json.dumps(index, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'build/sgdk_scenes')
    extract(ROOT, parser.parse_args().out)
