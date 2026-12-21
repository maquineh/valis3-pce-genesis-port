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

    keys=set()
    original=gx.event_pressed
    gx.event_pressed=lambda events,n,key:(n,key) in keys or original(events,n,key)
    jumps=[(280,29),(540,20),(748,16),(980,11)]
    enemies=ram_offset('stage_enemies')
    pause=0
    killed=False
    hit=False

    def before(core, n):
        nonlocal cam, ram
        if n == 2400:
            ram = core.retro_get_memory_data(2)
            cam = ctypes.c_uint16.from_address(ram + offset)

    def after(n, image):
        nonlocal base, ridge, pause, killed, hit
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
                # Exclude the partial 8px raster band at the split and the
                # cliff face that enters from the right at world X=352.
                for start,end,divisor in ((0,24-(rise%8),4),(32,64-rise,1)):
                    if end <= start:
                        continue
                    ref = base[start:end]
                    view = band[start+rise:end+rise]
                    if divisor==1 and x<256:
                        width=min(256,344-x)
                    else:
                        width=256
                    view=view[:,:width]
                    visible = np.isin(view,np.unique(ref))
                    err += np.count_nonzero(visible & (view != np.roll(ref,-(x//divisor),axis=1)[:,:width]))
                    if visible.mean() < .55:
                        err += 1000
                errors.append(err)
            error = min(errors)
        def byte(addr):
            return ctypes.c_uint8.from_address(ram+(addr^1)).value
        combat.append((n,byte(pose),byte(dive),byte(hp)))
        if n>finish+5:
            x=ctypes.c_uint16.from_address(ram+player).value
            if 405<=x<500 and pause<108:
                pause+=1
                if pause in (48,68,88):
                    keys.add((n+1,gx.BUTTONS['a']))
                killed |= not byte(enemies+9)
                hit |= byte(hp)<24
            elif x<1090:
                keys.add((n+1,gx.BUTTONS['right']))
            if jumps and x>=jumps[0][0] and ctypes.c_uint16.from_address(ram+player+6).value:
                _,hold=jumps.pop(0)
                keys.update((n+1+i,gx.BUTTONS['b']) for i in range(hold))
        if n > finish and ctypes.c_uint16.from_address(ram+player+6).value:
            x = ctypes.c_uint16.from_address(ram+player).value + 8
            y = ctypes.c_uint16.from_address(ram+player+2).value + 16
            for left,right,height in ((344,568,336),(600,792,320),(824,1024,352),(1048,1128,352)):
                if left <= x < right:
                    assert y == height
                    landings.add(left)
        rows.append((n, cam.value, colors, error))
        if n in [2450,2490,*samples,finish+10,finish+38,finish+60,finish+95,finish+140,finish+180,finish+300,finish+330,finish+165,finish+195,finish+210,finish+240,finish+278,finish+310,finish+350,finish+385]:
            gx.write_png(args.output / f'coast-{n}.png', image)

    sys.argv = ['layers', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--expect-video', 'pal' if args.pal else 'ntsc', '--frames', str(finish+650),
                '--no-audio-file']
    for event in ('600:start:4', '2100:right:4', '2250:start:4', '2450:right:45'):
        sys.argv.extend(['--event', event])
    gx.main(before_frame=before, after_frame=after)
    np.savetxt(args.output / 'layers.csv', rows, fmt='%d', delimiter=',',
               header='frame,camera,colors,changed_pixels')
    print(len(rows), np.max(rows, axis=0), max(rows, key=lambda r: r[3]))
    assert len({page.tobytes() for page in pages}) == 4
    assert len(rows) == finish+650-2450 and max(r[2] for r in rows) <= 61
    np.savetxt(args.output / 'combat.csv', combat, fmt='%d', delimiter=',',
               header='frame,scorpion_pose,dive_tick,hp')
    print(landings,sorted({r[1] for r in combat}),max(r[2] for r in combat),pause,killed,hit)
    assert landings == {344,600,824,1048}, landings
    assert set(range(7)) <= {r[1] for r in combat}
    assert max(r[2] for r in combat) >= 100
    assert max(r[1] for r in rows) >= 970
    assert max(r[3] for r in rows) < 100

    # Stop on each ledge to expose the attack windows. RAM is word-swapped.
    assert hit and killed


if __name__ == '__main__':
    main()
