#!/usr/bin/env python3
"""Compare shrine screenshots and ice/graveyard poses with PCE captures."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from pack_stage_actor_frames import PLAYER_POSES, STAGES
from pack_stage_state import OUT, ROOT, component_pixels, load
from pce_gfx import vce_word_to_rgb
from render_pce_state import word
from test_stage_physics_integration import run_case


STAGE1A_CONTACT_SHEET = (ROOT / 'build' / 'craft-stage-frames' /
                         'original-run' / 'shrine-input.png')
STAGE1A_DIRECT_SAMPLES = (
    # PCE frame, Mega CD frame, panel column/row, panel Y crop, actor x/y, pose.
    (100, 2550, 2, 0, 0, 16, 151, 0x8636),
    (125, 2412, 3, 0, 0, 16, 126, 0xAF6F),
    (225, 2603, 3, 1, 12, 22, 151, 0x8667),
    (250, 2710, 0, 2, 24, 46, 151, 0x8636),
)


def source_pose(state, pointer, size, origin, bank):
    cd = state['CDRAM']
    descriptors = cd[pointer + 1:pointer + 1 + cd[pointer] * 5]
    parts = [(x + origin[0], y + origin[1], tile, flags << 8)
             for flags, y, x, tile in struct.iter_unpack('<BbbH', descriptors)]
    indices = np.array(component_pixels(state['VRAM'], parts, *size))
    colors = struct.unpack_from('<16H', state['color_table'], (256 + bank * 16) * 2)
    rgb = np.array([vce_word_to_rgb(color) for color in colors], dtype=np.int16)
    return indices != 0, rgb[indices]


def backdrop(name, scroll_y=0, width=256, height=224):
    data = (OUT / (name + '_tiles.bin')).read_bytes()
    packed = np.frombuffer(data, dtype=np.uint8).reshape(-1, 8, 4)
    tiles = np.stack((packed >> 4, packed & 15), axis=-1).reshape(-1, 8, 8)
    maps = (OUT / (name + '_maps.bin')).read_bytes()
    words = struct.unpack('>64H', (OUT / (name + '_pal.bin')).read_bytes())
    colors = np.array([[((w >> s) & 7) * 255 // 7 for s in (1, 5, 9)] for w in words])
    info = json.loads((OUT / (name + '.json')).read_text())
    dimensions = info.get('background', {})
    cols = dimensions.get('columns', info.get('width', 32))
    rows = dimensions.get('rows', info.get('height', 24))
    # These samples stay on the first screen. Index zero exposes the backdrop.
    plane = np.empty((max(rows * 8, height + scroll_y), max(cols * 8, width), 3),
                     dtype=np.int16)
    plane[:] = colors[0]
    for cell, (entry,) in enumerate(struct.iter_unpack('>H', maps[:cols * rows * 2])):
        y, x = divmod(cell, cols)
        indices = tiles[entry & 0x7ff]
        line = (entry >> 13) & 3
        plane[y*8:y*8+8, x*8:x*8+8] = colors[np.where(indices, indices + line * 16, 0)]
    return plane[scroll_y:scroll_y+height, :width].copy()


def match(shot, background, pose, left, top, flip):
    mask, colors = pose
    if flip:
        mask, colors = mask[:, ::-1], colors[:, ::-1]
    height, width = mask.shape
    x0, x1 = max(0, left), min(shot.shape[1], left + width)
    visible = slice(x0 - left, x1 - left)
    mask, colors = mask[:, visible], colors[:, visible]
    actual = shot[top:top + height, x0:x1]
    expected = background[top:top + height, x0:x1].copy()
    expected[mask] = colors[mask]
    # Check transparent pixels too: a misplaced or leftover hardware piece fails.
    if np.max(np.abs(actual - expected)) > 20:
        return None
    ref = np.full((height, width, 3), (255, 0, 255), dtype=np.uint8)
    obs = ref.copy()
    ref[:, visible][mask], obs[:, visible][mask] = colors[mask], actual[mask]
    return Image.fromarray(ref), Image.fromarray(obs), int(mask.sum())


def verify_stage(args, stage, scene, direction, presses, spawn_x, y):
    name, tag, path, _ = stage
    label = tag.decode()
    ice = tag == b'STG3A'
    state = load(path)
    events = ['600:start:4', *[f'{2100 + i * 20}:{direction}:4' for i in range(presses)],
              '2250:start:4', '2600:right:36', '2650:left:12', '2680:a:4']
    probes = [] if tag == b'STG1A' else [
        (2550, 0, 0, False), (2605, 10, 1, False),
        (2612, 24, 2, False), (2665, 48, 0, True)]
    pointers = list(PLAYER_POSES)
    jump_frame = None
    if tag == b'STG1A':
        events.append('2400:b:4')
        events.extend(('2690:left:10', '2705:right:1'))
        direct_frames = {sample[1] for sample in STAGE1A_DIRECT_SAMPLES}
    else:
        direct_frames = set()
    events.sort(key=lambda event: int(event.split(':', 1)[0]))
    if ice:
        pointers.append(0x86C3)
        probes.append((2683, 48, 3, True))
    enemy_samples = range(2470, 2556, 5) if ice else ()
    captures = sorted({f for f, *_ in probes} | direct_frames | set(enemy_samples) |
                      ({jump_frame} if jump_frame is not None else set()))
    run = run_case(args, label, args.output / (label + '-save'), events, captures,
                   2720 if direct_frames else 2700)
    assert (run / 'ram_2550.bin').read_bytes()[0xf501] == scene, label + ' scene ID'
    pal = args.video == 'PAL'
    screen_width = 320 if pal and tag == b'STG1A' else 256
    screen_height = 240 if pal else 224
    background = backdrop(name, 9 if tag == b'STG1A' else 0,
                          screen_width, screen_height)
    shots = {f: np.array(Image.open(run / f'frame_{f:04}.png'), dtype=np.int16) for f in captures}
    player = [source_pose(state, ptr, (64, 48), (16, 48), 5) for ptr in pointers]
    witnesses = []
    for frame, dx, pose, flip in probes:
        left = spawn_x + dx - (40 if flip else 8)
        hit = match(shots[frame], background, player[pose], left, y - 32, flip)
        assert hit, (label, 'player pose', pose, frame, left, y - 32, flip)
        witnesses.append(hit)
        print(f'PASS: {label} player pose {pose}, frame {frame}: {hit[2]} opaque pixels')

    if direct_frames:
        contact = Image.open(STAGE1A_CONTACT_SHEET).convert('RGB')
        comparisons = []
        scenes = Image.new('RGB', (512, len(STAGE1A_DIRECT_SAMPLES) * 246),
                           (24, 24, 28))
        for index, (pce_frame, runtime_frame, col, row, y_offset,
                    left, top, pointer) in enumerate(STAGE1A_DIRECT_SAMPLES):
            source = np.array(contact.crop((col * 256, row * 240 + y_offset,
                                            (col + 1) * 256,
                                            row * 240 + y_offset + 224)), dtype=np.int16)
            pose = source_pose(state, pointer, (64, 48), (16, 48), 5)
            shot = shots[runtime_frame]
            mask, colors = pose
            pce_actor = source[top:top + 48, left:left + 64][mask]
            pce_delta = np.abs(pce_actor - colors[mask])
            assert np.all(pce_delta <= 20), (label, 'PCE pose descriptor', pce_frame)
            actual = shot[top:top + 48, left:left + 64][mask]
            delta = np.abs(actual - colors[mask])
            actor_within20 = np.all(delta <= 20, axis=1)
            assert actor_within20.all(), (label, 'Mega CD actor pixels', pce_frame,
                                           runtime_frame, int(delta.max()))

            reference = np.full((48, 64, 3), (255, 0, 255), dtype=np.uint8)
            observed = reference.copy()
            reference[mask] = source[top:top + 48, left:left + 64][mask].astype(np.uint8)
            observed[mask] = shot[top:top + 48, left:left + 64][mask].astype(np.uint8)
            witnesses.append((Image.fromarray(reference), Image.fromarray(observed),
                              int(mask.sum())))

            source_screen = source.astype(np.int16)
            target_screen = shot[:224, :256].astype(np.int16)
            bg_mask = np.ones((224, 256), dtype=bool)
            bg_mask[:48] = False  # Compare the HUD separately.
            bg_mask[top:top + 48, left:left + 64] = False
            if pce_frame == 250:
                bg_mask[48:146, 16:240] = False  # PCE dialogue is not ported yet.
            bg_delta = np.abs(target_screen[bg_mask] - source_screen[bg_mask])
            hud_delta = np.abs(target_screen[:48] - source_screen[:48])
            whole_delta = np.abs(target_screen - source_screen)
            comparisons.append({
                'pce_frame': pce_frame,
                'runtime_frame': runtime_frame,
                'pce_pose_descriptor': f'${pointer:04X}',
                'panel_y_offset': y_offset,
                'actor_origin': [left, top],
                'actor_pixels': int(mask.sum()),
                'actor_mae': round(float(delta.mean()), 3),
                'actor_max': int(delta.max()),
                'actor_within20': round(float(actor_within20.mean()), 4),
                'background_pixels': int(bg_mask.sum()),
                'background_mae': round(float(bg_delta.mean()), 3),
                'background_within20': round(float(np.all(bg_delta <= 20, axis=1).mean()), 4),
                'hud_pixels': 48 * 256,
                'hud_within20': round(float(np.all(hud_delta <= 20, axis=2).mean()), 4),
                'screen_mae': round(float(whole_delta.mean()), 3),
                'screen_within20': round(float(np.all(whole_delta <= 20, axis=2).mean()), 4),
            })
            print(f"PASS: {label} direct screenshot PCE {pce_frame} / Mega CD "
                  f"{runtime_frame}: actor {mask.sum()} px, max RGB error "
                  f"{delta.max()}, background "
                  f"{comparisons[-1]['background_within20']:.1%}, HUD "
                  f"{comparisons[-1]['hud_within20']:.1%}")
            title = Image.new('RGB', (512, 22), (24, 24, 28))
            from PIL import ImageDraw
            ImageDraw.Draw(title).text((4, 4), f'PCE {pce_frame}  |  Mega CD {runtime_frame}',
                                       fill=(232, 232, 232))
            scenes.paste(title, (0, index * 246))
            scenes.paste(Image.fromarray(source.astype(np.uint8)), (0, index * 246 + 22))
            scenes.paste(Image.fromarray(target_screen.astype(np.uint8)),
                         (256, index * 246 + 22))
        scenes.save(args.output / 'STG1A-frame-scenes.png')
        (args.output / 'STG1A-frame-comparison.json').write_text(
            json.dumps(comparisons, indent=2) + '\n', encoding='utf-8')

    if jump_frame is not None:
        left = spawn_x - 8
        jump_top = y - 32 - 25
        hit = match(shots[jump_frame], background, player[3], left, jump_top, False)
        assert hit, (label, 'PCE jump pose $868D', jump_frame, left, jump_top)
        witnesses.append(hit)
        print(f'PASS: {label} PCE jump pose $AF6F, frame {jump_frame}: {hit[2]} opaque pixels')

    if ice:
        for pose in range(0x2F, 0x35):
            ptr = word(state['CDRAM'], 0xA7E4 + 2 * pose)
            source = source_pose(state, ptr, (64, 64), (32, 64), 1)
            # The first patrol ranges from x=140 to 180. Its feet are at y=176.
            for frame in enemy_samples:
                hit = next((m for left in range(140 - 24, 181 - 24) for flip in (False, True)
                            if (m := match(shots[frame], background, source, left, 112, flip))), None)
                if hit:
                    witnesses.append(hit)
                    print(f'PASS: {label} patrol ${pose:02X}, frame {frame}: {hit[2]} opaque pixels')
                    break
            else:
                raise AssertionError(f'{label} never displayed patrol pose ${pose:02X}')

    for index, kind in enumerate(('reference', 'observed')):
        sheet = Image.new('RGB', (len(witnesses) * 64, 64), (255, 0, 255))
        for i, item in enumerate(witnesses):
            sheet.paste(item[index], (64 * i, 64 - item[index].height))
        sheet.save(args.output / f'{label}-{kind}.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('core', 'system', 'cue', 'output'):
        parser.add_argument('--' + option, type=Path, required=True)
    parser.add_argument('--video', choices=('NTSC', 'PAL'), default='NTSC')
    parser.add_argument('--stage', choices=('STG1A', 'STG3A', 'STG4A'),
                        help='verify one scene only')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for stage, settings in zip(STAGES, ((11, 'left', 3, 24, 183),
                                        (5, 'right', 5, 32, 160),
                                        (12, 'left', 2, 0, 96))):
        if args.stage and stage[1].decode() != args.stage:
            continue
        verify_stage(args, stage, *settings)


if __name__ == '__main__':
    main()
