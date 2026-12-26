"""Match the opaque PCE wave mask and converted colors in the GX power test."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from pack_stage2_wave import wave


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('state', type=Path)
    parser.add_argument('artifacts', type=Path)
    parser.add_argument('--pal', action='store_true')
    args = parser.parse_args()
    tiles = wave(args.state)
    for module in ('stage2', 'stage2a2'):
        assert tiles in (args.artifacts/'build'/f'{module}.mmd.elf').read_bytes()
    packed = np.frombuffer(tiles, dtype=np.uint8)
    pixels = np.stack((packed >> 4, packed & 15), axis=-1).reshape(12, 8, 8)
    mask = np.vstack([np.hstack((pixels[:4].reshape(32, 8), pixels[4:8].reshape(32, 8))),
                      np.hstack((pixels[8:10].reshape(16, 8), pixels[10:].reshape(16, 8)))])
    # Genesis Plus GX RGB565 captured by test_megacd_libretro.write_png.
    ramp = np.array([[65, 68, 0], [139, 137, 0], [205, 206, 0], [0, 0, 0], [238, 238, 238]])
    for sign, name in [(1, 'right'), (-1, 'left')]:
        rgb = np.asarray(Image.open(args.artifacts/'power'/f'wave-{name}.png').convert('RGB'))
        left = 120 + sign*(64 if args.pal else 56)
        crop = rgb[44:92, left:left+16:1][:, ::sign]
        opaque = mask != 0
        assert opaque.sum() == 229
        np.testing.assert_array_equal(crop[opaque], ramp[mask[opaque]-11])
        print(name, int(opaque.sum()), 'pixels matched')


if __name__ == '__main__':
    main()
