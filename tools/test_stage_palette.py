"""Check sprite palette reservations and lossless stage palette reordering."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
GFX = ROOT / 'game' / 'res' / 'gfx'
STEM = 'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48'
RESERVED = {8, 9, 15}
STAGES = ('stage2_state', 'stage2c_state', 'stage2c_green_state', 'stage2c_b_state',
          'stage3a_state', 'stage1a_state', 'stage4a_state')


def palette_pixels(tiles, maps):
    """Yield palette line, color index, and tile number for each map pixel."""
    if len(maps) % 2 or len(tiles) % 32:
        raise ValueError('invalid packed resource size')
    for i in range(0, len(maps), 2):
        word = int.from_bytes(maps[i:i + 2], 'big')
        tile, line = word & 0x7ff, (word >> 13) & 3
        tiledata = tiles[tile * 32:(tile + 1) * 32]
        if len(tiledata) != 32:
            raise ValueError('map references an unavailable tile')
        for byte in tiledata:
            yield line, byte >> 4, tile
            yield line, byte & 15, tile


class StagePaletteTests(unittest.TestCase):
    def test_sprite_slots_are_unused_by_all_stage_backgrounds(self):
        sprite = (GFX / 'player_spr.bin').read_bytes()
        indices = {n for byte in sprite for n in (byte >> 4, byte & 15)}
        self.assertEqual(indices, {0, *RESERVED})
        for stage in STAGES:
            with self.subTest(stage=stage):
                tiles = (GFX / (stage + '_tiles.bin')).read_bytes()
                maps = (GFX / (stage + '_maps.bin')).read_bytes()
                used = {index for line, index, _ in palette_pixels(tiles, maps) if line == 3}
                self.assertFalse(used & RESERVED, (stage, used))

    def test_coast_full(self):
        import pack_coast_full
        import struct
        data=(GFX/'coast_full.bin').read_bytes()
        self.assertEqual(len(data),320*32+384*2*(3+64))
        for tile, in struct.iter_unpack('>H',data[12544:]):
            self.assertTrue(tile==0 or 640<=tile<786)
        # Decode plane A as displayed. Every transparent pixel should
        # reach a blank cell or the map boundary through transparent pixels.
        import numpy as np
        cells=np.frombuffer(data,'>u2',offset=12544).reshape(384,64).T
        packed=np.frombuffer(data,'u1',count=146*32)
        tiles=np.stack((packed>>4,packed&15),axis=1).reshape(146,8,8)
        atlas=np.zeros((786,8,8),dtype='u1')
        atlas[640:]=tiles
        pixels=atlas[cells].transpose(0,2,1,3).reshape(512,3072)
        sea=(cells==0).repeat(8,0).repeat(8,1)
        sea[:,[0,-1]]=pixels[:,[0,-1]]==0
        sea[[0,-1]]=pixels[[0,-1]]==0
        while True:
            more=sea.copy()
            more[1:] |= sea[:-1]
            more[:-1] |= sea[1:]
            more[:,1:] |= sea[:,:-1]
            more[:,:-1] |= sea[:,1:]
            more &= pixels==0
            if np.array_equal(more,sea):
                break
            sea=more
        self.assertTrue(np.array_equal(sea,pixels==0))
        # Both internal ledges and the seam under the last platform.
        for x,y in ((244,40),(245,40),(274,22),(275,22),(352,28),(353,29)):
            self.assertTrue(atlas[cells[y,x]].all())
        # Open gap next to the slope. No detached strokes on the left.
        gap=sea[160:192,2248:2304]
        self.assertTrue(gap[:,8:].all())
        self.assertTrue((gap[:,1:]>=gap[:,:-1]).all())
        self.assertTrue(sea[352,2032:2040].all())
        heights=struct.unpack_from('>1152H',data,10240)
        self.assertEqual(heights[384],448)
        self.assertEqual(heights[383],192)
        self.assertTrue(all(h<=512 for h in heights))
        if (ROOT/'build/phase2/344-0.npy').exists():
            with tempfile.TemporaryDirectory() as tmp:
                pack_coast_full.generate(Path(tmp))
                self.assertEqual(data,(Path(tmp)/'coast_full.bin').read_bytes())

    def test_full_waterfall(self):
        import pack_falls
        import struct
        data=(GFX/'falls.bin').read_bytes()
        self.assertEqual(len(data), 320*32*3+192*32+32*32*2)
        for tile, in struct.iter_unpack('>H',data[:20480]+data[-2048:]):
            self.assertTrue(tile==0 or 1088<=tile<1280)
        grid=data[20480:30720]
        self.assertTrue(all(v<=8 for v in grid))
        self.assertEqual(grid[312*32+10],1)
        self.assertEqual(grid[22*32+26],1)
        if (ROOT/'build/phase2/344-1.npy').exists():
            with tempfile.TemporaryDirectory() as tmp:
                pack_falls.generate(Path(tmp))
                self.assertEqual(data,(Path(tmp)/'falls.bin').read_bytes())

    def test_waterfall_packing(self):
        import tempfile
        import pack_waterfall
        import struct
        with tempfile.TemporaryDirectory() as tmp:
            pack_waterfall.generate(Path(tmp))
            for kind in ('pal','maps','tiles','actors'):
                name = 'stage2a2_state_' + kind + '.bin'
                self.assertEqual((Path(tmp)/name).read_bytes(), (GFX/name).read_bytes())
        pal = struct.unpack('>64H', (GFX/'stage2a2_state_pal.bin').read_bytes())
        self.assertEqual((GFX/'stage2a2_state_pal.bin').read_bytes()[32:],
                         (GFX/'stage2_state_pal.bin').read_bytes()[32:])
        self.assertLessEqual(len(set(pal[1:16]+pal[17:32]+pal[33:48]+pal[49:])|{0}),61)
        maps = struct.unpack('>4256H',(GFX/'stage2a2_state_maps.bin').read_bytes())
        self.assertLess(max(w&2047 for w in maps), 64)
        self.assertEqual(len((GFX/'stage2a2_state_actors.bin').read_bytes()),1048*32)

    def test_phase2_actors_use_their_captured_palettes(self):
        import struct
        from extract_state import load, find_var
        from pce2md import pce_color_to_md
        for stage, source, enemy_line, enemy_frames in (

                ('stage2b_state', ROOT / (STEM + '.mc2'), 2, 3),):
            with self.subTest(stage=stage):
                raw = find_var(load(source), b'color_table')
                colors = [pce_color_to_md(v) for v in struct.unpack('<512H', raw)]
                pal = struct.unpack('>64H', (GFX / (stage + '_pal.bin')).read_bytes())
                off = 256 + enemy_line * 16
                self.assertEqual(list(pal[32:]), colors[off:off + 16] + colors[336:352])
                actors = (GFX / (stage + '_actors.bin')).read_bytes()
                poses = [actors[i:i + 1536] for i in range(0, len(actors), 1536)]
                self.assertEqual(len(set(poses)), 9 + enemy_frames)
                self.assertTrue(all(len(frame) == 1536 and any(frame) for frame in poses))
                maps = (GFX / (stage + '_maps.bin')).read_bytes()
                self.assertEqual(len(maps), 64 * 28 * 2)
                tiles = (GFX / (stage + '_tiles.bin')).read_bytes()
                self.assertTrue(any(index for _, index, _ in palette_pixels(tiles, maps)))

    def test_boss_palette_keeps_corridor_and_player_colors(self):
        import struct
        corridor = struct.unpack('>64H', (GFX / 'stage2c_b_state_pal.bin').read_bytes())
        arena = struct.unpack('>64H', (GFX / 'stage2_boss_pal.bin').read_bytes())
        player = struct.unpack('>64H', (GFX / 'stage2_state_pal.bin').read_bytes())
        tiles = (GFX / 'stage2c_b_state_tiles.bin').read_bytes()
        maps = (GFX / 'stage2c_b_state_maps.bin').read_bytes()
        # Transparent plane pixels expose the color-0 backdrop on both builds.
        used = {16 * line + index if index else 0
                for line, index, _ in palette_pixels(tiles, maps)}
        for i in used:
            self.assertEqual(arena[i], corridor[i], ('corridor color', i))
        self.assertEqual(arena[48:], player[48:])

    def test_reserved_color_conflict_fails_before_writing(self):
        state = ROOT / (STEM + '.mc4')
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'tools' / 'pack_state_window.py'),
                 str(state), 'conflict', '0', '8', '--reserve-line3', '8,9,15'],
                cwd=temp, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('uses reserved pixel indices', result.stderr)
            self.assertFalse((Path(temp) / 'game' / 'res' / 'gfx').exists())

    def test_reordered_palettes_preserve_the_generated_background(self):
        cases = (
            ('stage3a_state', ROOT / 'states' / 'stg3a_additional.mc4',
             ['32', '32', '--columns', '0,32', '--reserve-line3',
              '1,2,3,4,5,6,7,8,9,10,11,12,13,14,15', '--pack-all-palettes'],
             '0,1,2,2'),
        )
        for stage, state, pack_args, order in cases:
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as temp:
                args = [sys.executable, str(ROOT / 'tools' / 'pack_state_window.py'),
                        str(state), stage, *pack_args]
                subprocess.run(args, cwd=temp, check=True, capture_output=True, text=True)
                folder = Path(temp) / 'game' / 'res' / 'gfx'
                original = {kind: (folder / (stage + '_' + kind + '.bin')).read_bytes()
                            for kind in ('tiles', 'maps', 'pal')}
                subprocess.run(args + ['--palette-order', order],
                               cwd=temp, check=True, capture_output=True, text=True)
                updated = {kind: (folder / (stage + '_' + kind + '.bin')).read_bytes()
                           for kind in ('tiles', 'maps', 'pal')}
                def rendered_colors(resources):
                    return [resources['pal'][(line * 16 + index) * 2:
                                             (line * 16 + index + 1) * 2]
                            for line, index, _ in palette_pixels(
                                resources['tiles'], resources['maps'])]

                self.assertEqual(rendered_colors(original), rendered_colors(updated))
                for kind, data in updated.items():
                    self.assertEqual(data, (GFX / (stage + '_' + kind + '.bin')).read_bytes())


if __name__ == '__main__':
    unittest.main()
