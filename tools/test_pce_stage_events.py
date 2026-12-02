"""Compare the SGDK stage 1A admission code to actual HuC6280 execution."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from pce_cpu import HuC6280
from pce_stage_tables import frame_records
from rom_provenance import RomProvenance as R, track2_payload


class Machine:
    def __init__(self, disc, stage):
        self.mem = bytearray(65536)
        self.mem[0x4000:0x8000] = disc[R.ENGINE_SECTOR*2048:(R.ENGINE_SECTOR+8)*2048]
        self.mem[0xc000:0xe000] = disc[R.SAT_OVERLAY_SECTOR*2048:(R.SAT_OVERLAY_SECTOR+4)*2048]
        off = R.STAGE_SECTORS[stage]*2048
        self.stage = disc[off:off+R.STAGE_BYTES]
        self.mem[0xa000:0xc000] = self.stage[:8192]
        self.cpu = HuC6280(self.mem.__getitem__, self.mem.__setitem__)

    def run(self, start, stop=0x3001):
        self.cpu.pc, self.cpu.sp = start, 0xfd
        self.cpu.push(0x30)
        self.cpu.push(0)
        for _ in range(20000):
            self.cpu.step()
            if self.cpu.pc == stop:
                return
        raise AssertionError(f'PC {self.cpu.pc:04x} in retail routine {start:04x}')


# Independent implementation under test is the actual header consumed by SGDK.
NATIVE = r'''
#include <stdio.h>
#include "stage1a_events.h"
int main(void) {
    Stage1aEvents events = {0};
    unsigned int x, y;
    while (scanf("%u%u", &x, &y) == 2) {
        stage1a_events_step(&events, x, y, x);
        for (int i = 0; i < 10; i++) {
            Stage1aActor *a = &events.actor[i];
            if (a->active) printf("A %d %u %u %u %u %u %u %u %u %u\n", i,
                a->record_id, a->template_id, a->handler_id, a->animation_id,
                a->frame_id, a->palette, a->countdown, a->x_px, a->y_px);
        }
        for (int i = 0; i < 8; i++) {
            Stage1aProp *p = &events.prop[i];
            if (p->active) printf("P %d %u %u %u %u\n", i+4, p->record_id, p->value, p->x, p->y);
        }
        printf("E %u\n", events.opening_trigger);
    }
}
'''


class StageEventTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.disc = track2_payload(Path('.'))

    def test_all_frame_ids_and_sat_conversion(self):
        count = 0
        for stage in R.STAGE_SECTORS:
            m = Machine(self.disc, stage)
            for frame, offset in enumerate(frame_records(m.stage)['stage_offsets']):
                m.cpu.a = frame
                m.run(R.FRAME_LOOKUP)
                self.assertEqual(struct.unpack_from('<H', m.mem, 0xd8)[0], 0xa000 + offset)
                n = m.stage[offset]
                for flip in (0, 0x80):
                    struct.pack_into('<H', m.mem, 0xd8, 0xa000+offset)
                    m.mem[0xd1], m.mem[0x309a] = flip | 3, 64
                    struct.pack_into('<H', m.mem, 0xd2, 220)
                    struct.pack_into('<H', m.mem, 0xd6, 156)
                    struct.pack_into('<H', m.mem, 0x2d, 0x3800)
                    m.run(R.FRAME_TO_SAT)
                    for j in range(n):
                        attr, dy, dx, tile = struct.unpack_from('<BbbH', m.stage, offset+1+5*j)
                        if flip:
                            attr ^= 8
                            dx = ((-(32 if attr & 1 else 16) - dx + 128) % 256)-128
                        self.assertEqual(struct.unpack_from('<4H', m.mem, 0x3800+8*j),
                                         (156+dy, 220+dx, tile, (attr << 8) | 0x83))
                    self.assertEqual(m.mem[0x309a], 64-n)
                count += 1
        self.assertEqual(count, 987)

    def test_native_placement_timeline(self):
        cc = shutil.which('cc') or shutil.which('clang') or shutil.which('gcc')
        if not cc:
            self.skipTest('use a host C compiler for the native comparison')
        path = [(0,0), (1,0), (14,0), (15,0), (16,0), (0,32), (5,32)]
        path += [(x,32) for x in range(6,112)]
        path += [(250,250), (255,255), (4,32), (6,32)]
        m = Machine(self.disc, 'STG1A')
        ram = m.mem
        lines = []
        triggered = False
        for x,y in path:
            ram[0x29e7], ram[0x29e9] = x,y
            m.run(R.SPAWN_SCAN)
            m.run(0x68ed, 0x69ac)  # run through allocation
            m.run(0x69ac, 0x69dd)  # retire; next opcode remaps for rendering
            for i in range(10):
                if ram[0x23d9+i] & 0x80:
                    fields = [ram[a+i] for a in (0x23c0,0x29ce,0x26e0,0x243d,0x246f,0x2424,0x2488)]
                    xpos = (ram[0x2582+i] << 4) | (ram[0x2569+i] >> 4)
                    ypos = (ram[0x2550+i] << 4) | (ram[0x2537+i] >> 4)
                    lines.append(' '.join(map(str, ['A',i,*fields,xpos,ypos])))
            for i in range(4,12):
                if ram[0x2ee3+i]:
                    fields = [ram[0x2f07+i]+60,ram[0x2ee3+i],ram[0x2efb+i],ram[0x2eef+i]]
                    lines.append(' '.join(map(str, ['P',i,*fields])))
            # Execute the state-zero predicate up to its taken or untaken branch.
            ram[0x2581] = x
            m.run(0x6ec0, 0x6eca)
            m.cpu.step()
            transition = m.cpu.pc == 0x6ecc and not triggered
            triggered |= transition
            lines.append(f'E {int(transition)}')
        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / 'events.c'
            exe = cp.with_suffix('.exe')
            cp.write_text(NATIVE, encoding='ascii')
            subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-Igame/src',str(cp),'-o',str(exe)],check=True)
            out = subprocess.check_output([str(exe)],input=''.join(f'{x} {y}\n' for x,y in path),text=True)
        self.assertEqual(out.splitlines(), lines)


if __name__ == '__main__':
    unittest.main()
