#!/usr/bin/env python3
"""Pack stage-local player frames for the shrine, ice castle and alternate graveyard."""
import argparse
import struct
from pathlib import Path

from pack_stage2c_actors import descriptor_frame, remap_pixels
from pack_stage_state import OUT, ROOT, STEM, load
from pack_state_window import used_colors_by_line
from pce2md import pce_color_to_md
from render_pce_state import word

STATES = ROOT / 'states'
# Background pack, stage tag, source, free MD line for PCE player palette 5.
STAGES = (
    ('stage1a_state', b'STG1A', STATES / (STEM + '.stg1a.mc1'), 3),
    ('stage3a_state', b'STG3A', STATES / 'stg3a_additional.mc4', 3),
    ('stage4a_state', b'STG4A', STATES / (STEM + '.mc9'), 3),
)
PLAYER_POSES = (0x8636, 0x8651, 0x865C)
# The gameplay samples show $8667 on the walk frame and $AF6F in the jump.
STAGE1A_PLAYER_POSES = (0x8636, 0x8651, 0x8667, 0xAF6F)


def background_palette(name):
    tiles = (OUT / (name + '_tiles.bin')).read_bytes()
    maps = (OUT / (name + '_maps.bin')).read_bytes()
    entries = [(word & 0x7ff, (word >> 13) & 3) for word, in struct.iter_unpack('>H', maps)]
    palette = list(struct.unpack('>64H', (OUT / (name + '_pal.bin')).read_bytes()))
    return palette, used_colors_by_line([entries], tiles)


def share_line(tiles, colors, palette, line, used):
    """Assign every opaque source color an exact, nontransparent MD slot."""
    slots = {palette[line * 16 + i]: i for i in sorted(used[line]) if i}
    free = iter(i for i in range(1, 16) if i not in used[line])
    mapping = [0] * 16
    indices = {i for pair in tiles for i in (pair >> 4, pair & 15)}
    for i in sorted(indices - {0}):
        color = colors[i]
        if color not in slots:
            slot = next(free, None)
            if slot is None:
                raise ValueError(f'no exact slot for color {color:#05x} on line {line}')
            slots[color] = slot
            palette[line * 16 + slot] = color
            used[line].add(slot)
        mapping[i] = slots[color]
    return remap_pixels(tiles, mapping)


def patrol_animation(cd, vram):
    # Animation $1C is played backwards through its (duration, pose) pairs.
    # Expand object updates into tile offsets; $FF holds the last frame.
    start = word(cd, 0xA744 + 2 * 0x1C)
    sequence = [(cd[start + 2 * i], cd[start + 2 * i - 1])
                for i in range(cd[start], 0, -1)]
    poses = list(dict.fromkeys(pose for pose, ticks in sequence))
    if poses != list(range(0x2F, 0x35)) or sequence[-1][1] != 0xFF:
        raise ValueError('unexpected STG3A patrol animation')
    ticks = bytes(poses.index(pose) for pose, duration in sequence[:-1] for _ in range(duration))
    frames = b''.join(descriptor_frame(cd, vram, word(cd, 0xA7E4 + 2 * pose), 64, 64, 32, 64)
                      for pose in poses)
    return frames, bytes([len(ticks)]) + ticks + bytes([poses.index(sequence[-1][0])])


def generate(name, tag, path, player_line):
    state = load(path)
    vram, cd = state['VRAM'], state['CDRAM']
    if cd[0xA000:0xA005] != tag:
        raise ValueError(f'{path}: expected {tag.decode()}')
    colors = [pce_color_to_md(v) for v, in struct.iter_unpack('<H', state['color_table'])]
    palette, used = background_palette(name)
    if used[player_line] - {0}:
        raise ValueError(f'{name}: the background occupies player line {player_line}')
    # Index zero is transparent. Only populate the sprite's opaque entries.
    palette[player_line * 16 + 1:(player_line + 1) * 16] = colors[337:352]
    if tag == b'STG1A':
        pointers = STAGE1A_PLAYER_POSES
    else:
        pointers = PLAYER_POSES + ((0x86C3,) if tag == b'STG3A' else ())
    actors = bytearray()
    for ptr in pointers:
        actors.extend(descriptor_frame(cd, vram, ptr, 64, 48, 16, 48))

    resources = {}
    if tag == b'STG3A':
        patrol, resources['stage3a_patrol_steps.bin'] = patrol_animation(cd, vram)
        # Both groups of three SAT pieces select PCE sprite palette 1.
        if any(word(state['SAT'], i * 8 + 6) & 15 != 1 for i in (3, 4, 5, 7, 8, 9)):
            raise ValueError('unexpected STG3A patrol palette')
        actors.extend(share_line(patrol, colors[272:288], palette, 2, used))
        heart = (OUT / 'player_spr.bin').read_bytes()[4 * 32:5 * 32]
        grays = {8: 0xEEE, 9: 0xCCC, 15: 0xAAA}
        actors.extend(share_line(heart, grays, palette, 2, used))

    resources[name + '_actors.bin'] = actors
    resources[name + '_actor_pal.bin'] = struct.pack('>64H', *palette)
    print(f'{tag.decode()}: {len(pointers)} player poses, {len(actors)} bytes')
    return resources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    resources = {}
    for stage in STAGES:
        resources.update(generate(*stage))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in resources.items():
        (args.output / name).write_bytes(data)


if __name__ == '__main__':
    main()
