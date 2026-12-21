"""Convert up to four aligned PNG sheets into one Genesis scene palette."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image


def convert(image):
    rgba = np.array(image.convert('RGBA'))
    h, w = rgba.shape[:2]
    if w % 8 or h % 8:
        raise ValueError("Pad each sheet to multiples of eight pixels")
    if not np.isin(rgba[:, :, 3], [0, 255]).all():
        raise ValueError("Alpha must be binary")
    opaque = rgba[:, :, 3] == 255
    pixels = (rgba[:, :, :3][opaque].astype('int32') * 7 + 127) // 255
    colors, counts = np.unique(pixels, axis=0, return_counts=True)
    # Merge the least costly pair in weighted RGB until the line fits.
    centers = colors.astype(float)
    while len(centers) > 15:
        delta = centers[:, None] - centers
        cost = (delta**2 @ [3, 6, 2]) / (1/counts[:, None] + 1/counts)
        np.fill_diagonal(cost, np.inf)
        i, j = np.unravel_index(cost.argmin(), cost.shape)
        centers[i] = np.average(centers[[i,j]], axis=0, weights=counts[[i,j]])
        counts[i] += counts[j]
        counts = np.delete(counts, j)
        centers = np.delete(centers, j, axis=0)
    palette = np.unique(np.rint(centers).astype(int), axis=0)
    ids = np.zeros((h,w), dtype='uint8')
    if len(palette):
        ids[opaque] = 1 + (((pixels[:,None]-palette)**2) @ [3,6,2]).argmin(axis=1)
    preview = rgba.copy()
    preview[opaque,:3] = (palette[ids[opaque]-1]*255+3)//7
    tiles = ids.reshape(h//8,8,w//8,8).transpose(0,2,1,3)
    packed = (tiles[...,::2]*16 + tiles[...,1::2]).tobytes()
    return palette, packed, Image.fromarray(preview)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheets', nargs='+', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--backdrop', default='000000')
    args = parser.parse_args()
    if len(args.sheets)>4:
        parser.error('At most four sheets, one per palette line')
    bg = bytes.fromhex(args.backdrop)
    if len(bg)!=3:
        parser.error('Use RRGGBB')
    args.out.mkdir(parents=True, exist_ok=False)
    cram = [0]*64
    def word(rgb):
        r,g,b=map(int,rgb)
        return r*2+g*32+b*512
    cram[0]=word([(c*7+127)//255 for c in bg])
    manifest=[]
    for line,path in enumerate(args.sheets):
        with Image.open(path) as image:
            palette, raw, preview = convert(image)
        for i,color in enumerate(palette):
            cram[line*16+1+i]=word(color)
        stem=str(line)+'-'+path.stem
        preview.save(args.out/(stem+'.png'))
        (args.out/(stem+'.4bpp')).write_bytes(raw)
        manifest.append(dict(line=line, sheet=path.name, colors=len(palette),
                             tiles=len(raw)//32, size=preview.size))
    visible=len({cram[0]} | {cram[m['line']*16+i] for m in manifest
                              for i in range(1,m['colors']+1)})
    assert visible<=61
    (args.out/'cram.bin').write_bytes(struct.pack('>64H',*cram))
    report=json.dumps(dict(visible_budget=visible, sheets=manifest),indent=2)
    (args.out/'scene.json').write_text(report)
    print(report)


if __name__=='__main__':
    main()
