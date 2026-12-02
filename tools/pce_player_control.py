"""Execute the TJCD0009 STG1A player routines and compare the native target.

This focused test invokes the retail control, integration and animation entry
points with scripted held/edge masks. Other actors and interrupts are outside
the test. The save state supplies the CD RAM bank registers and stage setup.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from pce_cpu import HuC6280
from pce_state import decompress, parse
from rom_provenance import RomProvenance, track2_payload


class PlayerSource(RomProvenance):
    CONTROL = 0x47C9
    INTEGRATE = 0x4CD9
    ANIMATE = 0x4FC4
    SCREEN_FROM_WORLD = 0x4F7B
    CHARACTER_TABLE_SECTOR = 300
    CHARACTER_SEQUENCES = 0x4A8
    STAGE_SEQUENCES = 0x744


class RetailPlayer:
    def __init__(self, root, payload, character, x, y):
        s = PlayerSource
        state = next((root / 'states').glob('*stg1a.mc1'))
        fields = parse(decompress(state))
        self.ram = bytearray(fields['BaseRAM'][2])
        cdram = fields['CDRAM'][2]
        engine = payload[s.ENGINE_SECTOR * 2048:][:0x4000]
        assert cdram[:len(engine)] == engine
        start = s.STAGE_SECTORS['STG1A'] * 2048
        stage = payload[start:start + s.STAGE_BYTES]
        character_data = payload[s.CHARACTER_TABLE_SECTOR * 2048:][:0x2000]
        assert cdram[0x8000:0x8400] == character_data[:0x400]
        assert cdram[0xa000:0xa010] == stage[:16]
        self.banks = {
            0x80: engine[:8192], 0x81: engine[8192:],
            0x82: cdram[0x4000:0x6000], 0x83: cdram[0x6000:0x8000],
            0x84: character_data, 0x85: stage[:8192],
            0x86: stage[8192:16384], 0x87: stage[16384:24576],
            0x00: (root / 'syscard3.pce').read_bytes()[:8192],
        }
        self.cpu = HuC6280(self.read, self.write)
        self.psg_writes = []
        self.sound_ids = []
        self.cpu.mpr = list(fields['MPR'][2])
        assert self.read(0xfff5) == 0x80
        # Initialize controlled test conditions from the captured room.
        self.ram[0x20:0x24] = bytes(4)
        self.ram[0x26] = self.ram[0x27] = 0
        self.ram[0x378] = character
        self.ram[0x38a] = self.ram[0x398] = self.ram[0x39a] = self.ram[0x39b] = 0
        self.ram[0x3a0] = self.ram[0x3a5] = self.ram[0x37a] = 0
        self.ram[0x4a0] = self.ram[0x4b9] = 0
        self.ram[0x9e6:0x9ea] = bytes(4)
        self.ram[0x568], self.ram[0x581] = x % 16 * 16, x // 16
        self.ram[0x536], self.ram[0x54f] = y % 16 * 16, y // 16
        self.ram[0x43c] = 255
        self.call(s.SCREEN_FROM_WORLD)
        self.call(s.ANIMATE)

    def read(self, a):
        if a < 0x200 or 0x2000 <= a < 0x4000:
            return self.ram[a & 8191]
        if 0x800 <= a <= 0x809:
            return 0  # the instruction executor pre-reads absolute STA operands
        return self.banks[self.cpu.mpr[a >> 13]][a & 8191]

    def write(self, a, v):
        if a < 0x200 or 0x2000 <= a < 0x4000:
            self.ram[a & 8191] = v
        elif 0x800 <= a <= 0x809:
            self.psg_writes.append((a, v))
        else:
            raise ValueError(f'unexpected write at ${a:04X}')

    def call(self, entry):
        self.cpu.pc = entry
        self.cpu.sp = 253
        self.cpu.push(0x30)
        self.cpu.push(0)
        for _ in range(6000):
            if self.cpu.pc == 0x7c3c:
                self.sound_ids.append(self.cpu.a)
            self.cpu.step()
            if self.cpu.pc == 0x3001:
                return
        raise ValueError(f'routine ${entry:04X} failed to return (PC ${self.cpu.pc:04X})')

    def step(self, held):
        r = self.ram
        r[0x22] = held & ~r[0x23]
        r[0x23] = held
        for entry in (PlayerSource.CONTROL, PlayerSource.INTEGRATE, PlayerSource.ANIMATE):
            self.call(entry)
        camera_x = (r[0x9e7] * 256 + r[0x9e6]) // 16
        camera_y = (r[0x9e9] * 256 + r[0x9e8]) // 16
        signed = lambda v: (v ^ 128) - 128
        return ((camera_x + r[0x386]) * 256 + r[0x38a],
                (r[0x54f] * 256 + r[0x536]) // 16,
                camera_x, camera_y, signed(r[0x4b9]), signed(r[0x4a0]),
                r[0x26], r[0x40a], r[0x43c], r[0x455], r[0x46e], r[0x487])


def compare(root, cc):
    payload = track2_payload(root)
    src = PlayerSource
    char_bank = payload[src.CHARACTER_TABLE_SECTOR * 2048:][:8192]
    stage = payload[src.STAGE_SECTORS['STG1A'] * 2048:][:src.STAGE_BYTES]
    response = payload[src.ENGINE_SECTOR * 2048 + 0x1f9b:][:19]
    header = root / 'game/src/stage1a_player.h'
    harness = [
        '#include <stdio.h>', '#include <stdint.h>',
        'typedef uint8_t u8; typedef uint16_t u16; typedef int16_t s16; typedef int32_t s32;',
        f'#include "{header.as_posix()}"'
    ]
    for name, data in [('stage', stage[:0x6000]), ('bank', char_bank), ('responses', response)]:
        harness.append(f'static const u8 {name}[] = {{' + ','.join(map(str, data)) + '};')
    harness.append("""
static u8 stage1a_cell_response(u8 x, u8 y) {
    u8 page = stage[0x2000 + (y & 240) + (x >> 4)];
    if (!page) return 0;
    u8 cell = stage[0x2900 + page*256 + (y & 15)*16 + (x & 15)];
    u8 property = stage[0x2100 + cell];
    return property < 19 ? responses[property] : 0;
}
static const u8 *stage1a_sequence(u8 id) {
    const u8 *b = id >= 128 ? stage : bank;
    int i = (id >= 128 ? 0x744 : 0x4a8) + (id & 127) * 2;
    return b + (b[i] + b[i+1] * 256 - 0xa000);
}
int main(void) {
    int x,y,c,held; Stage1aPlayer p;
    if(scanf("%d%d%d",&c,&x,&y)!=3) return 1;
    stage1a_init(&p,x,y,c,0);
    while(scanf("%d",&held)==1) {
        stage1a_step(&p,held);
        unsigned flags=p.attacking|p.jumping*2|p.airborne*4|p.lookingUp*8|p.crouched*16|p.left*128;
        printf("%ld %d %d %d %d %d %u %u %u %u %u %u\\n", (long)p.x, p.y,
            p.cameraX,p.cameraY,p.vx,p.vy,flags,p.action,p.selector,p.remaining,p.frame,p.delay);
    }
    return 0;
}
""")
    traces = [
        (0, 32, 800, [(0x20, 30), (0, 5)]),
        (3, 32, 208, [(0, 3), (0x20, 80), (0, 25), (0x80, 64), (3, 14)]),
        (0, 32, 208, [(0, 2), (0x20, 65), (0x21, 19), (0x20, 44), (2, 1),
                        (0, 30), (0x42, 1), (0x40, 28), (0x11, 27), (0, 80)]),
        (1, 64, 208, [(0x80, 45), (0x20, 35), (0x23, 3), (0x20, 55), (0, 40)]),
        (2, 64, 208, [(0x01, 6), (0, 45), (0x42, 20), (0, 20)]),
    ]
    n = 0
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        test = path / 'compare.c'
        exe = path / ('compare.exe' if os.name == 'nt' else 'compare')
        test.write_text('\n'.join(harness))
        subprocess.run([cc, '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', str(test), '-o', str(exe)], check=True)
        for char, x, y, script in traces:
            oracle = RetailPlayer(root, payload, char, x, y)
            masks = [mask for mask, repeat in script for _ in range(repeat)]
            stdin = f'{char} {x} {y}\n' + '\n'.join(map(str, masks))
            result = subprocess.run([str(exe)], input=stdin, text=True, capture_output=True, check=True)
            output = result.stdout.splitlines()
            assert len(output) == len(masks)
            for tick, (mask, line) in enumerate(zip(masks, output)):
                found = tuple(map(int, line.split()))
                expected = oracle.step(mask)
                if expected != found:
                    raise AssertionError(f'character {char}, tick {tick}, input {mask:02x}\n'
                                         f'PCE    {expected}\nTarget {found}')
            n += len(masks)
    print(f'{n} player updates match disc execution across {len(traces)} controlled STG1A setups.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cc', default=os.environ.get('CC') or shutil.which('cc') or shutil.which('gcc'))
    args = parser.parse_args()
    if not args.cc:
        parser.error('pass --cc PATH for a native C compiler')
    compare(Path(__file__).resolve().parents[1], args.cc)
