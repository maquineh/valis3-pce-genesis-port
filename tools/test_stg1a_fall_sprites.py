"""Check all room-2 replay updates against the H32 sprite limits."""
from pathlib import Path
import re
import unittest

from pack_stg1a_room2_early_events import read_table

SRC = Path(__file__).resolve().parents[1] / 'game/src'


def source(stem):
    return (SRC / f'stage1a_room2_{stem}.h').read_text()


def define(header, name):
    return int(re.search(rf'^#define {name} (\d+)$', header, re.M)[1])


def actors(kind):
    data = source(kind + '_event_assets')
    prefix = f'stage1a_room2_{kind}_'
    pieces = read_table(data, prefix + 'chunks', 6)
    frames = read_table(data, prefix + 'frames', 9)
    assets = read_table(data, prefix + 'assets', 5)
    result = {}
    for frame, asset in zip(frames, assets, strict=True):
        obj, pose, flip, width, _, start, count, ox, oy = frame
        assert asset[:2] == (obj, pose)
        parts = []
        for tile, x, y, w, h, _ in pieces[start:start + count]:
            assert w in (8, 16, 24, 32) and h in (8, 16, 24, 32)
            assert tile + w * h // 64 <= asset[3]
            parts.append(((-ox - x - w if flip else ox + x), oy + y, w, h))
        assert len(parts) == count
        result[obj, pose] = parts
    return result


class FallSprites(unittest.TestCase):
    def test_scanline_budget(self):
        intro = read_table(source('native_assets'), 'stage1a_room2_native_intro', 6)
        replay = source('actor_replay')
        updates = read_table(replay, 'stage1a_room2_actor_replay', 6)
        self.assertEqual(len(updates), define(replay, 'STAGE1A_ROOM2_ACTOR_REPLAY_COUNT'))
        x = {obj: define(replay, f'STAGE1A_ROOM2_TYPE{obj}_SCREEN_X') for obj in (19, 20, 22)}
        switch = define(source('script_sprites'),
                        'STAGE1A_ROOM2_SCRIPT_SPRITE_PALETTE_RESTORE_UPDATE')
        early, late = actors('early'), actors('late')
        for height in (224, 240):
            peak = (0, 0, 0)
            for tick, (y19, y20, y22, a, b, flags) in enumerate(updates):
                table = early if tick < switch else late
                active = []
                if flags & 1:
                    active.append((20, b & 127, y20 + ((b & 128) << 1)))
                if a & 127:
                    active.extend([(19, a & 127, y19 - 32), (22, 125, y22 + ((a & 128) << 1))])
                sprites = [(y, w, h) for t, _, y, w, h, _ in intro if t == tick]
                for obj, pose, anchor in active:
                    for dx, dy, w, h in table[obj, pose]:
                        left, top = x[obj] + dx, anchor + dy
                        if left < 256 and left + w > 0 and top < height and top + h > 48:
                            sprites.append((top, w, h))
                counts, pixels = [0] * height, [0] * height
                for top, w, h in sprites:
                    for line in range(max(top, 0), min(top + h, height)):
                        counts[line] += 1
                        pixels[line] += w
                measured = (len(sprites), max(counts), max(pixels))
                for value, limit in zip(measured, (64, 16, 256)):
                    self.assertLessEqual(value, limit, (height, tick, measured))
                peak = tuple(map(max, zip(peak, measured)))
            print(f'H32x{height}: peak sprites, sprites/line, pixels/line = {peak}')

    def test_shared_colors(self):
        asm = (SRC / 'stage1a_state_res.s').read_text()
        block = asm.split('GLABEL res_stage1a_room2_native_pal_late\n')[1].split('.align')[0]
        colors = [int(s, 16) for line in block.splitlines() if line.startswith('.word ')
                  for s in line[6:].split(',')]
        self.assertEqual(len(colors), 64)
        for a, b in ((24, 14), (28, 12), (31, 15)):
            self.assertEqual(colors[a], colors[b])


if __name__ == '__main__':
    unittest.main()
