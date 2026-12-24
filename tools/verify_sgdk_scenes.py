"""Compare the generated VDP planes and SAT with the PCE save-state previews."""
import argparse
import json
from pathlib import Path
import struct

from pce_state import decompress

ROOT = Path(__file__).resolve().parents[1]


def render(folder, name, info):
    def blob(kind):
        return (folder / f'{name}_{kind}.bin').read_bytes()
    width, height = info['screen_cols'] * 8, info['screen_rows'] * 8
    art = blob('tiles')
    palette = struct.unpack('>64H', blob('pal'))
    # Mednafen's default PCE palette stores the eight component levels at
    # intervals of 36. Compare in the captured frame's colour space.
    rgb = [tuple((word >> shift & 7) * 36 for shift in (1, 5, 9)) for word in palette]
    def pixel(tile, x, y):
        pair = art[32 * tile + 4 * y + x // 2]
        return pair & 15 if x & 1 else pair >> 4
    plane = list(struct.iter_unpack('>H', blob('maps')))
    if len(plane) != width * height // 64:
        raise ValueError(f'{name}: incorrect plane length')
    frame = [0] * (width * height)
    priority = bytearray(len(frame))
    for i, (entry,) in enumerate(plane):
        row, col = divmod(i, width // 8)
        for dy in range(8):
            for dx in range(8):
                value = pixel(entry & 2047, dx ^ (7 if entry & 0x800 else 0),
                              dy ^ (7 if entry & 0x1000 else 0))
                pos = (row*8+dy)*width + col*8 + dx
                if value:
                    frame[pos] = (entry >> 13 & 3)*16 + value
                    priority[pos] = entry >> 15
    sprites = list(struct.iter_unpack('>4H', blob('sat')))
    chain = []
    slot = 0
    while slot not in chain:
        chain.append(slot)
        slot = sprites[slot][1] & 127
        if not slot:
            break
    else:
        raise ValueError(f'{name}: cyclic SAT')
    # First opaque sprite at a pixel wins sprite-to-sprite arbitration.
    occupied = bytearray(len(frame))
    for slot in chain:
        yw, size, attr, xw = sprites[slot]
        w, h = ((size >> 10 & 3)+1)*8, ((size >> 8 & 3)+1)*8
        x, y = (xw & 511)-128, (yw & 511)-128
        for dy in range(max(0,-y), min(h,height-y)):
            for dx in range(max(0,-x), min(w,width-x)):
                pos = (y+dy)*width+x+dx
                u = w-1-dx if attr & 0x800 else dx
                v = h-1-dy if attr & 0x1000 else dy
                value = pixel((attr & 2047)+(u//8)*(h//8)+v//8, u%8, v%8)
                if value and not occupied[pos]:
                    occupied[pos] = 1
                    if attr >> 15 or not priority[pos]:
                        frame[pos] = (attr >> 13 & 3)*16+value
    return bytes(channel for idx in frame for channel in rgb[idx])


def compare(folder, name):
    info = json.loads((folder/f'{name}.json').read_text())
    frame = render(folder, name, info)
    state = decompress(ROOT/info['source'])
    w, h = struct.unpack_from('<II', state, 24)
    if (w, h) != (288, 232):
        raise ValueError(f'{name}: unsupported preview size')
    preview = memoryview(state)[32:32+w*h*3]
    if not any(preview):
        return {'stage': name, 'comparison': 'black fade reference'}
    matches = error = samples = 0
    # The 256-pixel raster is resampled to a 288-pixel preview. Sample just
    # the two outer columns of each 8:9 group to minimize interpolation error.
    for y in range(184):
        for group in range(32):
            for sx, px in ((0,0), (7,8)):
                dst = (y*256+8*group+sx)*3
                src = ((48+y)*288+9*group+px)*3
                expected = preview[src:src+3]
                actual = frame[dst:dst+3]
                matches += actual == expected
                error += sum(abs(a-b) for a,b in zip(actual,expected))
                samples += 1
    return {'stage': name, 'samples': samples, 'exact_rgb': matches,
            'mean_channel_error': round(error/(samples*3), 4)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenes', type=Path, default=ROOT/'build/sgdk_scenes')
    args = parser.parse_args()
    for prefix in json.loads((args.scenes/'index.json').read_text()):
        print(json.dumps(compare(args.scenes, prefix)))
