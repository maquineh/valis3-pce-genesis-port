"""Extract the PCE stage engine's map, tile properties and indexed frame records.

Run from the project root. --scene-dir emits compact SGDK terrain scenes. The
report retains original PCE words, frame indices, aliases and source hashes.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import struct

from pce2md import pce_color_to_md, pce_tile_to_md
from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance as R, track2_source


def page_cells(block, page):
    start = R.FIRST_PAGE + (page - 1) * 256
    if not 1 <= page <= (R.TILES - R.FIRST_PAGE) // 256:
        raise ValueError(f"page {page} extends outside the disc terrain bank")
    return block[start:start + 256]


def terrain_tables(block):
    grid = block[R.WORLD_GRID:R.WORLD_GRID + 256]
    pages = {page: page_cells(block, page) for page in sorted(set(grid) - {0})}
    quads = list(struct.iter_unpack('<4H', block[R.METATILES:R.METATILES + 2048]))
    return grid, pages, quads


def frame_records(block):
    """Preserve aliases in the source index. Each piece has five encoded bytes."""
    pointers = []
    for (ptr,) in struct.iter_unpack('<H', block[R.FRAME_POINTERS:R.PLACEMENT_Y]):
        if not ptr:
            break
        offset = ptr - R.CPU_STAGE_BASE
        if not R.PLACEMENT_LATCH + 92 <= offset < R.WORLD_GRID:
            raise ValueError(f"frame pointer outside the stage bank: {ptr:#06x}")
        pointers.append(offset)
    records = {}
    ordered = sorted(set(pointers))
    for start, limit in zip(ordered, ordered[1:] + [R.WORLD_GRID]):
        count = block[start]
        end = start + 1 + 5 * count
        if end > limit:
            raise ValueError(f"frame at {start:#x} overlaps the next record")
        records[f'0x{start:04X}'] = [block[i:i+5].hex() for i in range(start+1, end, 5)]
    return {'stage_offsets': pointers, 'pieces_by_stage_offset': records}


def compare_state(block, state, sections):
    cdram = sections['HuC']['CDRAM'][2]
    if cdram[R.STAGE_NAME_IN_CDRAM:R.STAGE_NAME_IN_CDRAM + 5] != block[:5]:
        raise ValueError(f"stage label mismatch in {state}")
    ram, vram = sections['MAIN']['BaseRAM'][2], sections['VDC']['VRAM'][2]
    x0, y0 = ram[0x9e7], ram[0x9e9]  # Work RAM $29E7/$29E9, used by $5CC8
    grid, pages, quads = terrain_tables(block)
    compared = 0
    for y in range(y0, y0 + 17):
        for x in range(x0, x0 + 17):
            page = grid[(y & 240) | ((x & 255) >> 4)]
            if not page:
                continue
            cell = pages[page][(y & 15) * 16 + (x & 15)]
            for pos, expected in enumerate(quads[cell]):
                vx, vy = (x * 2 + pos % 2) % 64, (y * 2 + pos // 2) % 64
                observed, = struct.unpack_from('<H', vram, (vy * 64 + vx) * 2)
                if observed != expected:
                    raise ValueError(f"{state}: BAT ({vx},{vy}) {observed:#06x} != {expected:#06x}")
                compared += 1
    if not compared:
        raise ValueError(f"{state}: no occupied terrain cells in the captured window")
    return {'path': str(state), 'sha256': sha256(state.read_bytes()).hexdigest(),
            'origin_metatiles': [x0, y0], 'matched_bat_words': compared}


def components(color):
    return (color >> 3 & 7, color >> 6 & 7, color & 7)


def distance(a, b):
    return sum((x-y)**2 for x, y in zip(components(a), components(b)))


def pack_scene(block, directory, *, palette_limit=4, name=None):
    grid, pages, quads = terrain_tables(block)
    usage = Counter()
    for page, instances in Counter(grid).items():
        if page:
            for cell in pages[page]:
                for word in quads[cell]:
                    usage[word] += instances
    words = sorted(usage)
    palettes = [struct.unpack_from('<16H', block, R.PALETTE + 32*i) for i in range(16)]
    patterns = {}
    for word in words:
        tile = (word & 4095) - 0x100
        if not 0 <= tile < 512:
            raise ValueError(f"unverified terrain pattern index: {word & 4095:#05x}")
        offset = R.TILES + 32 * tile
        patterns[word] = bytes(pce_tile_to_md(block[offset:offset+32]))

    lines = sorted({word >> 12 for word in words})
    options = {}
    for source in lines:
        for target in lines:
            # MD index zero is transparent. Preserve opaque source pixels even
            # if two entries in the target palette have the same RGB value.
            remap = [0]
            errors = [0]
            for i in range(1, 16):
                best = min(range(1, 16), key=lambda j: distance(palettes[source][i], palettes[target][j]))
                remap.append(i if source == target else best)
                errors.append(distance(palettes[source][i], palettes[target][remap[-1]]))
            options[source, target] = remap, errors
    pixels = {w: Counter(v for b in patterns[w] for v in (b >> 4, b & 15)) for w in words}
    costs = {(w, line): sum(n * options[w >> 12, line][1][i] for i,n in pixels[w].items())
             for w in words for line in lines}
    chosen = min(combinations(lines, min(palette_limit, len(lines))),
                 key=lambda subset: sum(usage[w] * min(costs[w, line] for line in subset) for w in words))
    tiles = {bytes(32): 0}
    target_words = {}
    changed_pixels = 0
    for w in words:
        line = min(chosen, key=lambda target: (costs[w, target], target != w >> 12))
        remap, errors = options[w >> 12, line]
        target_tile = bytes((remap[b >> 4] << 4) | remap[b & 15] for b in patterns[w])
        tile_id = tiles.setdefault(target_tile, len(tiles))
        target_words[w] = tile_id | (chosen.index(line) << 13)
        changed_pixels += usage[w] * sum(n for i,n in pixels[w].items() if errors[i])
    target_quads = b''.join(struct.pack('>4H', *(target_words.get(w, 0) for w in quad)) for quad in quads)
    packed_map = grid + target_quads + b''.join(pages.get(i, bytes(256)) for i in range(1, max(pages)+1))
    for page, cells in pages.items():
        for i, cell in enumerate(cells):
            decoded = packed_map[2304 + 256 * (page-1) + i]
            actual = struct.unpack_from('>4H', packed_map, 256 + 8 * decoded)
            if actual != tuple(target_words[w] for w in quads[cell]):
                raise ValueError("packed metatile disagrees with source")
    palette_bytes = b''.join(struct.pack('>16H', *(pce_color_to_md(c) for c in palettes[line])) for line in chosen)
    first = next(i for i, page in enumerate(grid) if page)
    name = name or block[:5].decode().lower() + '_terrain'
    meta = {'tiles': len(tiles), 'screens': 1, 'screen_cols': 512, 'screen_rows': 512,
            'map_format': 'pce_metatiles', 'camera_x': (first % 16)*32, 'camera_y': (first//16)*32,
            'source_palette_lines': chosen, 'remapped_opaque_pixels': changed_pixels,
            'terrain_pixels': 64 * sum(usage.values())}
    directory.mkdir(parents=True, exist_ok=True)
    for suffix, data in [('maps', packed_map), ('tiles', b''.join(tiles)),
                         ('pal', palette_bytes.ljust(128, b'\0')), ('sat', b'')]:
        (directory / f'{name}_{suffix}.bin').write_bytes(data)
    (directory / f'{name}.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return name, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--track', type=Path, help='raw Mode 1 track or single-BIN image')
    parser.add_argument('--index01', type=int, help='INDEX 01 sector in the supplied file')
    parser.add_argument('--output', type=Path, default=Path('build/pce_parity/stages.json'))
    parser.add_argument('--scene-dir', type=Path)
    parser.add_argument('--check-states', action='store_true', help='compare every local .mcN gameplay capture')
    args = parser.parse_args()
    if args.track is None:
        if args.index01 is not None:
            parser.error('--index01 requires --track')
        source, index01 = track2_source(Path('.'))
    else:
        source, index01 = args.track, args.index01 or 0
    digest = sha256()
    with source.open('rb') as media:
        for chunk in iter(lambda: media.read(1 << 20), b''):
            digest.update(chunk)
    report = {'image': str(source), 'image_sha256': digest.hexdigest(),
              'track': 2, 'index01': index01, 'stages': {}}
    captures = {}
    if args.check_states:
        files = sorted(Path('.').glob('*.mc[0-9]')) + sorted(Path('states').glob('*.mc[0-9]'))
        if not files:
            parser.error('no gameplay states available')
        for f in files:
            sections = parse_sections(decompress(f))
            cdram = sections['HuC']['CDRAM'][2]
            name = cdram[R.STAGE_NAME_IN_CDRAM:R.STAGE_NAME_IN_CDRAM+5].decode()
            if name not in R.STAGE_SECTORS:
                parser.error(f'{f}: unknown stage label {name!r}')
            captures.setdefault(name, []).append((f, sections))
    prefixes = []
    with source.open('rb') as track:
        for name, sector in R.STAGE_SECTORS.items():
            block = R.read_stage(track, name, index01_sector=index01)
            grid, pages, quads = terrain_tables(block)
            stage = {'sector': sector, 'stage_sha256': sha256(block).hexdigest(),
                     'page_grid': list(grid), 'pages': {k:v.hex() for k,v in pages.items()},
                     'metatiles': quads, 'cell_properties': list(block[R.CELL_PROPERTIES:R.CELL_PROPERTIES+256]),
                     'frame_table': frame_records(block),
                     'captures': [compare_state(block, f, s) for f, s in captures.get(name, [])]}
            if args.scene_dir:
                prefix, stage['sgdk'] = pack_scene(block, args.scene_dir)
                prefixes.append(prefix)
            report['stages'][name] = stage
            print(f"{name}: {len(pages)} pages, {len(stage['frame_table']['stage_offsets'])} frame pointers,"
                  f" {sum(c['matched_bat_words'] for c in stage['captures'])} verified BAT words")
    if args.scene_dir:
        (args.scene_dir / 'terrain_index.json').write_text(json.dumps(prefixes), encoding='utf-8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
