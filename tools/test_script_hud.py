"""Check window allocation, opacity and palette use against the packed PCE inputs."""
import struct
import unittest
from pack_script_hud import gfx


def read(name):
    return (gfx / (name + '.bin')).read_bytes()


def cells(raw):
    return [v for v, in struct.iter_unpack('>H', raw)]


class ScriptHud(unittest.TestCase):
    def compare_map(self, old, new, indices):
        self.assertEqual(len(old), len(new))
        for a, b in zip(cells(old), cells(new)):
            self.assertEqual(a & ~0x6000, b & ~0x6000)
            if a != b:
                self.assertIn(a & 2047, indices)

    def compare_tiles(self, old, new, allowed):
        self.assertEqual(len(old), len(new))
        self.assertEqual(len(new) % 32, 0)
        for i, (a, b) in enumerate(zip(old.hex(), new.hex())):
            if a != b:
                self.assertIn(i // 64, allowed)
                self.assertNotIn('0', (a, b))

    def test_meeting(self):
        a, b = read('stage1a_room1_window'), read('script_meeting')
        self.compare_map(a[:320], b[:320], {1281, 1282, 1288, 1289})
        self.compare_tiles(a[320:], b[320:], {1, 2, 3, 8, 9})
        self.assertEqual(b[416:448].hex(), ''.join((c*3+'0')*2 for c in '16ff6610'))

    def test_descent(self):
        a, b = read('stage1a_room2_native_hud_maps'), read('script_windows')
        self.assertEqual(a[:480], b[:480])
        self.compare_map(a, b, {1397, 1398, 1399, 1404, 1439, 1440, 1441, 1450})
        old, new = read('stage1a_room2_native_hud_tiles'), read('script_descent')
        self.compare_tiles(old, new, {33, 34, 35, 40, 51, 52, 53, 62})
        self.assertEqual(new[1120:1152].hex(), ''.join((c*3+'f')*2 for c in 'daccaadf'))
        for i in (33, 34, 35, 40, 51, 52, 53, 62):
            tile = new[32*i:32*i+32].hex()
            self.assertNotIn('0', tile)
            self.assertIn('f', tile)

    def test_digits(self):
        a, b = read('stage1a_clock_tiles'), read('script_clock')
        self.compare_tiles(a, b, range(40, 50))
        self.assertEqual(set(b[1280:].hex()), set('2acf'))


if __name__ == '__main__':
    unittest.main()
