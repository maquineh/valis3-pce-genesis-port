"""Check coast scroll and visible colors during a direct Genesis Plus GX run."""
import argparse
import ctypes
from pathlib import Path
from test_stage_physics_integration import run_case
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
    def ram_offset(name):
        return int(re.search(r'(?m)^([0-9a-fA-F]+) [bB] '+name+'$', symbols)[1],16) & 65535

    cam = base = ridge = ram = None
    pose = ram_offset('scorpion_pose')
    dive = ram_offset('dive_tick')
    hp = ram_offset('stage_combat')
    player = ram_offset('stage_player')
    combat = []
    landings = set()
    rows = []
    pages = []
    hz = 50 if args.pal else 60
    finish = 2494 + 22*hz
    samples = [2510 + t*hz for t in (0,6,11,17)]

    def before(core, n):
        nonlocal cam, ram
        if n == 2400:
            ram = core.retro_get_memory_data(2)
            cam = ctypes.c_uint16.from_address(ram + offset)

    def after(n, image):
        nonlocal base, ridge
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
            # Allow one frame for the VDP scroll table to reach the screen.
            errors = []
            for x in range(max(0,cam.value-4),cam.value+1):
                rise = min(40, max(0,x-96)//4)
                err = 0
                if rise == 40 and cam.value > 270:
                    if ridge is None:
                        # The first 64px repeat is clear of the incoming patrol.
                        # Anchor the repeat at the camera position in this frame.
                        ridge = (np.tile(pixels[40:80,:64],(1,4)), cam.value//4)
                        assert np.unique(ridge[0]).size >= 3
                    expected = np.roll(ridge[0], ridge[1]-x//4, axis=1)
                    mountains = pixels[40:80]
                    visible = np.isin(mountains,np.unique(expected))
                    assert visible.mean() > .70
                    err += np.count_nonzero(visible & (mountains != expected))
                for start,end,divisor in ((0,24,4),(32,64-rise,1)):
                    if end <= start:
                        continue
                    ref = base[start:end]
                    view = band[start+rise:end+rise]
                    visible = np.isin(view,np.unique(ref))
                    err += np.count_nonzero(visible & (view != np.roll(ref,-(x//divisor),axis=1)))
                    if visible.mean() < .55:
                        err += 1000
                errors.append(err)
            error = min(errors)
        def byte(addr):
            return ctypes.c_uint8.from_address(ram+(addr^1)).value
        combat.append((n,byte(pose),byte(dive),byte(hp)))
        if n > finish and ctypes.c_uint16.from_address(ram+player+6).value:
            x = ctypes.c_uint16.from_address(ram+player).value + 8
            y = ctypes.c_uint16.from_address(ram+player+2).value + 16
            for left,right,height in ((224,432,144),(480,656,128),(704,880,160),(928,1024,144)):
                if left <= x < right:
                    assert y == height
                    landings.add(left)
        rows.append((n, cam.value, colors, error))
        if n in [2450,2490,*samples,finish+10,finish+38,finish+60,finish+95,finish+140,finish+180,finish+300,finish+330,finish+165,finish+195,finish+210,finish+240,finish+278,finish+310,finish+350,finish+385]:
            gx.write_png(args.output / f'coast-{n}.png', image)

    sys.argv = ['layers', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--expect-video', 'pal' if args.pal else 'ntsc', '--frames', str(finish+425),
                '--no-audio-file']
    for event in ('600:start:4', '2100:right:4', '2250:start:4', f'2450:right:{finish+425-2450}', *(f'{finish+t}:b:15' for t in (24,147,259,371))):
        sys.argv.extend(['--event', event])
    gx.main(before_frame=before, after_frame=after)
    np.savetxt(args.output / 'layers.csv', rows, fmt='%d', delimiter=',',
               header='frame,camera,colors,changed_pixels')
    print(len(rows), np.max(rows, axis=0), max(rows, key=lambda r: r[3]))
    assert len({page.tobytes() for page in pages}) == 4
    assert len(rows) == finish+425-2450 and max(r[2] for r in rows) <= 61
    np.savetxt(args.output / 'combat.csv', combat, fmt='%d', delimiter=',',
               header='frame,scorpion_pose,dive_tick,hp')
    assert landings == {224,480,704,928}, landings
    assert set(range(7)) <= {r[1] for r in combat}
    assert max(r[2] for r in combat) >= 100
    assert max(r[1] for r in rows) == 768
    assert max(r[3] for r in rows) < 100

    # Stop on each ledge to expose the attack windows. RAM is word-swapped.
    enemies = ram_offset('stage_enemies')
    for name, duration, inputs in (
            ('sting',240,[]), ('dive',340,['2754:b:15']),
            ('counter',256,['2705:a:3','2725:a:3','2745:right:84',
                            '2793:b:15','2870:a:3'])):
        path = run_case(args, name, args.output/(name+'-save'),
                        ['600:start:4','2100:right:4','2250:start:4',
                         f'2450:right:{duration}','2494:start:3','2519:b:15',
                         '2642:b:15',*inputs],
                        [2707,2709,2720,2727,2830,2840,2872,2880],2900)
        def read(frame, address):
            return (path/f'ram_{frame}.bin').read_bytes()[address ^ 1]
        if name == 'sting':
            assert read(2709,hp) - read(2720,hp) == 8
        elif name == 'dive':
            assert read(2830,hp) - read(2840,hp) == 8
            assert read(2840,dive) > 52 and read(2880,dive) > 90
        else:
            assert read(2709,enemies+8) == 1 and read(2727,enemies+8) == 0
            assert read(2872,enemies+20) == 1


if __name__ == '__main__':
    main()
