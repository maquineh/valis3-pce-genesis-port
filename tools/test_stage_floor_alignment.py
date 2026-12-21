#!/usr/bin/env python3
"""Genesis Plus GX, US/NTSC. Check STG1A and start STG2A with full health for both plane wraps."""

import argparse
from pathlib import Path

from PIL import Image
from stg1a_roof_route import ROOF_EVENTS

from test_stage_physics_integration import check, run_case, state, symbol


def foot_line(image, centre, coast=False):
    # Look for the lowest boot highlight. The coast uses a different palette.
    for y in range(image.height - 1, 48, -1):
        for x in range(centre - 18, centre + 18):
            r, g, b = image.getpixel((x, y))
            # T35 rooftop boots have an olive sole below the highlight.
            if image.width == 320 and coast and (r,g,b)==(139,137,0):
                return y + 1
            if coast:
                if r > 180 and g > 170 and b < 74:
                    return y + 1
            elif r > 175 and 145 < g < 185 and 100 < b < 160:
                return y + 1
    raise AssertionError('no visible boot near x=%d' % centre)


def grass_top(image, x):
    # Ignore the sea, distant rocks and individual dark pixels.
    run = 0
    for y in range(80, 195):
        r, g, b = image.getpixel((x, y))
        run = run + 1 if r >= 32 and g < 135 and b < 64 else 0
        if run == 5:
            return y - 4
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    roof = {2550: 40, 2570: 68, 2610: 132, 2910: 138, 3050: 58, 4250: 140}
    # Both sides of the plane wrap, including the frame of the map upload.
    coast = (2453, 2620, 2621, 2622, 2633, 2748, 2749, 2750, 2753)
    # Locate the first fall into the gap after skipping the dialogue
    # from campaign RAM instead of assuming one fixed death frame.
    # The subtitled rescue movie can add 44 frames before the coast.
    # Allow that load time, then leave a full slope's walk after respawn.
    # Sample every four frames so we catch the first visible pose before
    # invulnerability starts blinking the player off for four frames.
    probes = range(8785, 9024, 4)
    after_respawn = 9180
    captures = run_case(args, 'route', args.output / 'save',
                        ['600:start:4', '2230:left:4', '2255:left:4', '2280:left:4',
                         '2325:start:4', *ROOF_EVENTS, "8500:start:12", "8530:start:12", "8560:start:12", "8580:right:680", "8700:start:3", "8868:b:15", "8991:b:15", "9103:b:15"],
                        [*roof, 8640, *probes, *(f + 1 for f in probes), after_respawn], 9305)
    def lives(frame):
        return (captures / f'ram_{frame}.bin').read_bytes()[0xf506]
    initial = lives(8640)
    respawn = next((f for f in probes if lives(f) == initial - 1), None)
    check(respawn is not None, 'missing the first jump costs one life')
    campaign = captures

    for frame, centre in roof.items():
        image = Image.open(captures / f'frame_{frame}.png').convert('RGB')
        feet = foot_line(image, centre, coast=frame == 4250)
        check(158 <= feet <= 170 if frame == 2610 else feet == 200,
              f'STG1A frame {frame} boot line y={feet}')
        if frame < 3000:
            r, g, b = image.getpixel((5, 200))
            edge = r > 125 and g < 50 and b < 50
        else:
            # Two repeats of the roof cap. A single sample can land on a
            # black seam when the camera advances by one extra update.
            cap = [85 < r < 115 and 85 < g < 115 and 50 < b < 80
                   for r, g, b in (image.getpixel((x, 200)) for x in range(4, 12))]
            edge = cap[:4] == cap[4:] and sum(cap) == 6
        check(edge, f'STG1A frame {frame} roof edge at y=200')

    # A tap reaches the wall below its top. A held jump clears the same gap.
    offset = symbol(args.artifacts, 'stage2')
    for label, button in [('short', '2525:b:1'), ('long', '2519:b:15')]:
        path = run_case(args, label, args.output / (label + '-save'),
                        ['600:start:4', '2100:right:4', '2250:start:4',
                         '2450:right:135', '2494:start:3', button],
                        [2518, 2543, 2558, 2640], 2650)
        def sample(n):
            return state(path / f'ram_{n}.bin', offset)
        def life(n):
            return (path / f'ram_{n}.bin').read_bytes()[0xf506]
        check(life(2518) - life(2640) == int(label == 'short'), label + ' jump life count')
        if label == 'short':
            x, y, vy, grounded = sample(2543)
            check(192 <= x + 8 < 224 and y > 160 and vy > 0 and not grounded,
                  'short jump falls against the wall without snapping up')
            check(sample(2640) == (32, 160, 0, 1), 'return after falling')
        else:
            x, y, vy, grounded = sample(2558)
            check(224 <= x + 8 < 384 and y == 128 and not vy and grounded,
                  'held jump lands on the upper platform')

    captures = run_case(args, 'coast', args.output / 'coast-save',
                        ['600:start:4', '2100:right:4', '2250:start:4', '2450:right:600', '2494:start:3', '2519:b:15', '2642:b:15', '2754:b:15', '2866:b:15'],
                        coast, 3050)
    heights = (Path(__file__).resolve().parents[1] /
               'game/res/gfx/stage2_state_floor.bin').read_bytes()
    offset = symbol(args.artifacts, 'stage2')
    for frame in (*coast, 8640, respawn, respawn + 1, after_respawn):
        if frame >= 8640:
            captures = campaign
        image = Image.open(captures / f'frame_{frame}.png').convert('RGB')
        x, y, vy, grounded = state(captures / f'ram_{frame}.bin', offset)
        camera = min(max(x - 120, 0), 768)
        check(grounded and not vy and y + 16 == heights[x + 8],
              f'STG2A frame {frame} grounded at ({x}, {y})')
        # Sample away from the player. Allow one frame of camera latency,
        # the jagged grass cap, and occasional occlusion by a sprite.
        matches = 0
        for column in (*range(8,104,8), *range(160,249,8)):
            if heights[camera + column] == 255:
                continue
            top = grass_top(image, column)
            if top is not None and abs(top + 3 - heights[camera + column]) <= 2:
                matches += 1
        check(matches >= 9, f'STG2A frame {frame} visible cliff matches collision')
        # Work RAM updates before the next sprite list reaches the display.
        # 2753 is the off phase of the scorpion damage blink.
        if frame in (2453, 2633, 2748, 8640, respawn + 1):
            feet = foot_line(image, x + 8 - camera, coast=True)
            check(abs(feet - y - 16) <= 2, f'STG2A frame {frame} boot line y={feet}')
        if frame == respawn:
            check(32 <= x < 100, 'respawn returns to the opening platform')
        if frame == after_respawn:
            check(x > 256, 'movement resumes across the platforms after death')


if __name__ == '__main__':
    main()
