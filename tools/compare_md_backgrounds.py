"""Compare the same emulated port frame on both builds against a USA room reference."""
import argparse
import csv
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

BASE = Path('build/stg1a-rooftops-20261212')
CASES = [
    ('Cidade', 0, 'city251/2650'),
    ('Floresta', 5, 'forest/frame-2850'),
    ('Lago', 6, 'forest/frame-4650'),
    ('Fortaleza', 7, 'keep/keep-6000'),
    ('Muralha', 11, 'keep/keep-10560'),
    ('Castelo', 13, 'castle/frame-3500'),
    ('Interior', 14, 'castle/frame-5500'),
    ('Prova', 15, 'castle/frame-10000'),
    ('Cavernas', 17, 'stage4/frame-13000'),
    ('Torre', 21, 'stage5/frame-3000'),
    ('Galeria', 22, 'stage5/frame-4500'),
    ('Torre superior', 23, 'stage5/frame-6000'),
    ('Galeria final', 24, 'stage5/frame-8000'),
]


def edges(image):
    # A boundary is visible when two directly adjacent pixels differ.
    rgb = np.asarray(image)
    return np.concatenate([np.any(np.diff(rgb, axis=i), axis=2).ravel() for i in (0, 1)])


def compare(region, out, revision):
    current = revision == 253
    builds = ('252b', '253b') if current else ('251', '252b')
    cases = CASES.copy()
    if current:
        cases[1] = ('Floresta', 5, 'forest/frame-3450')
        cases[1:1] = [
            ('Queda', 2, 'city253route/fall400'),
            ('Queda tardia', 2, 'city253route/fall980'),
            ('Telhado', 25, 'city253route/frame_8399'),
        ]
    grid = Image.new('RGB', (960, 252*len(cases)), '#101723')
    draw = ImageDraw.Draw(grid)
    for j, (name, room, frame) in enumerate(cases):
        ref = Path(f'build/gx251/{room}/frame_2500.png')
        paths = [BASE/f't{t}-{region}/{frame}.png' for t in builds]
        images = [Image.open(p).convert('RGB') for p in [ref, *paths]]
        before, after = map(edges, images[1:])
        gained = np.count_nonzero(after & ~before)
        lost = np.count_nonzero(before & ~after)
        changed = np.count_nonzero(np.any(np.asarray(images[1]) != np.asarray(images[2]), axis=2))
        out.writerow([region, name, room, frame, gained, lost, gained-lost, changed])
        for k, (img, label) in enumerate(zip(images, (f'Mega Drive USA  /  {room:02}', f'T{revision-1} '+region, f'T{revision} '+region))):
            x, y = k*320, j*252
            draw.text((x+12,y+6), name+'   /   '+label, fill='#9dedce' if k==2 else 'white')
            grid.paste(img, (x+(320-img.width)//2, y+24))
    grid.save(f'build/compare{revision}-{region}.png')
    preview = Image.new('RGB', (960, 504))
    samples = ('Muralha', 'Prova') if current else ('Fortaleza', 'Castelo')
    for row, scene in enumerate(samples):
        y = 252 * next(i for i, case in enumerate(cases) if case[0] == scene)
        preview.paste(grid.crop((0, y, 960, y+252)), (0, row*252))
    preview.save(f'build/preview{revision}-{region}.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', type=int, choices=(252,253), default=252)
    revision = parser.parse_args().revision
    with open(f'build/edges{revision}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow('region scene room frame gained lost net changed_pixels'.split())
        for region in ('NTSC','PAL'):
            compare(region, writer, revision)

