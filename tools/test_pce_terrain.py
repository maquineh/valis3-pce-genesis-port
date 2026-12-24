"""Compare the extracted pages with the original HuC6280 terrain routines."""
from pathlib import Path
import struct
import unittest

from pce_cpu import HuC6280
from pce_stage_tables import terrain_tables
from rom_provenance import RomProvenance as R, track2_source


class TerrainExecutionTest(unittest.TestCase):
    def test_retail_page_rows_and_property_lookup(self):
        path, index01 = track2_source(Path('.'))
        mem = bytearray(65536)
        cpu = HuC6280(mem.__getitem__, mem.__setitem__)

        def call(entry):
            cpu.sp = 0xfd
            cpu.pc = entry
            cpu.push(0x30)
            cpu.push(0x00)
            for _ in range(600):
                cpu.step()
                if cpu.pc == 0x3001:
                    return
            self.fail(f'HuC6280 routine {entry:#06x} did not return')

        with path.open('rb') as disc:
            for i in range(8):
                disc.seek((index01 + R.ENGINE_SECTOR + i) * 2352 + 16)
                start = R.ENGINE_BASE + i * 2048
                mem[start:start + 2048] = disc.read(2048)
            for name in R.STAGE_SECTORS:
                with self.subTest(name=name):
                    block = R.read_stage(disc, name, index01)
                    # The game calls $417E to map the terrain bank pair at $A000.
                    mem[0xa000:0xe000] = block[R.WORLD_GRID:R.TILES]
                    grid, pages, quads = terrain_tables(block)
                    for page in sorted(set(grid)):
                        pos = grid.index(page)
                        for y in range(16):
                            mem[0xd2] = (pos % 16) * 16
                            mem[0xd3] = (pos // 16) * 16 + y
                            mem[0xfc], mem[0xf8], cpu.x = 16, page, 0
                            call(R.ROW_LOOKUP)
                            pointers = struct.unpack_from('<16H', mem, 0x29ee)
                            if page == 0:
                                self.assertEqual(pointers, (0,) * 16)
                                continue
                            for x, pointer in enumerate(pointers):
                                cell = pages[page][16*y+x]
                                self.assertEqual(struct.unpack_from('<4H', mem, pointer), quads[cell])
                            # Exercise the actual world-coordinate and property lookup
                            # on alternating edges and diagonal positions of every page.
                            x = (y + page) % 16
                            mem[0xd2] += x
                            call(R.COLLISION_LOOKUP)
                            code = block[R.CELL_PROPERTIES + pages[page][16*y+x]]
                            self.assertEqual(mem[0xf8], mem[0x5f9b + code] if code < 19 else 0)


if __name__ == '__main__':
    unittest.main()
