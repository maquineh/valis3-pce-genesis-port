"""Check the HUD resource slices consumed by the four Mega CD modules."""
import re
import struct
import unittest
from pathlib import Path

GAME = Path(__file__).resolve().parents[1] / 'game'
GFX = GAME / 'res/gfx'
BANK = (GFX / 'hud_ink.bin').read_bytes()


def window(offset):
    return struct.unpack_from('>160H', BANK, offset)


def shape(data):
    return [i != '0' for i in data.hex()]


class HudInkTests(unittest.TestCase):
    def test_includes(self):
        spans = []
        for name in ('stage1a', 'stage2', 'stage2a2', 'stage2b'):
            source = (GAME / 'src' / (name + '_state_res.s')).read_text()
            for pos, size in re.findall(r'hud_ink\.bin",(\d+),(\d+)', source):
                spans.append((int(pos), int(size)))
        end = 0
        for start, length in sorted(spans):
            self.assertEqual(start, end)
            end += length
        self.assertEqual(end, len(BANK))

    def test_h40(self):
        source = (GAME / 'src/hud_ink.h').read_text()
        pixels = ''.join(re.findall(r'0x([0-9a-f]{4})', source))
        self.assertEqual(len(pixels), 19 * 64)
        self.assertLessEqual(1452 + 19, 1472)
        self.assertEqual(pixels[-128:], self.bars('0'))
        for offset in (0, 320):
            cells = window(offset)
            for row in (0, 1):
                start = 40 * row + 4
                self.assertEqual(cells[start:start+12], (0x6000 | (1469+row),)*12)
        for name in ('stage1a_room0_map', 'stage1a_room0_stream_map'):
            ids = {v & 2047 for v, in struct.iter_unpack('>H', (GFX / (name+'.bin')).read_bytes())}
            self.assertFalse(ids.intersection({205,206,212,213}))

    @staticmethod
    def bars(zero):
        return ''.join((v*3+zero)*2 for v in '16ff661'+zero+'7777777'+zero)

    def test_coast_and_waterfall(self):
        for offset in (640, 2208):
            cells = window(offset)
            start = offset+320
            bars = ''.join(BANK[start+32*t:start+32*(t+1)].hex() for t in (4,14))
            self.assertEqual(bars,self.bars('e'))
            for i in (36,68):
                self.assertTrue(all(a>>13 & 3 == 3 for a in cells[i:i+12]))
            for i in (101,133):
                self.assertTrue(all(a>>13 & 3 == 2 for a in cells[i:i+17]))

    def test_forest(self):
        tiles = BANK[4096:5344]
        self.assertEqual(shape(tiles),shape((GFX/'stage2b_state_tiles.bin').read_bytes()[5824:7072]))
        self.assertEqual(shape(BANK[5344:6240]),shape((GFX/'forest_gauge.bin').read_bytes()[:896]))
        bars = ''.join(tiles[32*t:32*(t+1)].hex() for t in (34,20))
        self.assertEqual(bars,self.bars('0'))


if __name__ == '__main__':
    unittest.main()
