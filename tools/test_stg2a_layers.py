"""Check coast scroll and visible colors during a direct Genesis Plus GX run."""
import argparse
import ctypes
from pathlib import Path
import re
import sys

import numpy as np
import test_megacd_libretro as gx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--pal', action='store_true')
    args = parser.parse_args()
    symbols = (args.artifacts / 'build/stage2.mmd.elf.sym').read_text()
    offset = int(re.search(r'(?m)^([\da-fA-F]+)\s+b camera_x$', symbols)[1], 16) & 65535
    cam = base = None
    rows = []
    pages = []
    hz = 50 if args.pal else 60
    finish = 2494 + 22*hz
    samples = [2510 + t*hz for t in (0,6,11,17)]

    def before(core, n):
        nonlocal cam
        if n == 2400:
            cam = ctypes.c_uint16.from_address(core.retro_get_memory_data(2) + offset)

    def after(n, image):
        nonlocal base
        if n < 2450:
            return
        w, h, pitch, fmt, raw = image
        assert fmt == 2 and w == 256, (n, w, h, fmt)
        pixels = np.ndarray((h, w), '<u2', raw, strides=(pitch, 2))
        colors = np.count_nonzero(np.bincount(pixels.ravel()))
        band = pixels[40:104]
        if base is None:
            base = band.copy()
        if n in samples:
            assert cam.value == 0
            pages.append(pixels[48:128].copy())
        error = 0
        if n > finish + 5:
            # The distant island ends at row 71. Near rocks track the ledge.
            for region, divisor in ((slice(0,32),4), (slice(32,64),1)):
                ref, view = base[region], band[region]
                visible = np.isin(view, np.unique(ref))
                assert visible.mean() > .55 and np.unique(ref).size >= 4
                latency = 4 if cam.value in (256,512) else 2
                error += min(np.count_nonzero(visible & (view != np.roll(ref, -(x//divisor), axis=1)))
                             for x in range(max(0,cam.value-latency),cam.value+1))
        rows.append((n, cam.value, colors, error))
        if n in [2450,2490,*samples,finish+10,finish+180,finish+300]:
            gx.write_png(args.output / f'coast-{n}.png', image)

    sys.argv = ['layers', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--expect-video', 'pal' if args.pal else 'ntsc', '--frames', str(finish+400),
                '--no-audio-file']
    for event in ('600:start:4', '2100:right:4', '2250:start:4', f'2450:right:{finish+400-2450}'):
        sys.argv.extend(['--event', event])
    gx.main(before_frame=before, after_frame=after)
    np.savetxt(args.output / 'layers.csv', rows, fmt='%d', delimiter=',',
               header='frame,camera,colors,changed_pixels')
    print(len(rows), np.max(rows, axis=0), max(rows, key=lambda r: r[3]))
    assert len({page.tobytes() for page in pages}) == 4
    assert len(rows) == finish+400-2450 and max(r[2] for r in rows) <= 61
    assert max(r[1] for r in rows) >= 512
    assert max(r[3] for r in rows) < 100


if __name__ == '__main__':
    main()
