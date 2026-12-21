#!/usr/bin/env python3
"""Re-run the STG1A room initializer and capture each live BAT/VRAM map.

This invokes the already-resident room initializer at $42A3 with room IDs
0-3, using the supplied static STG1A save as the starting RAM image. It does
not pretend to be a synchronized gameplay replay and fails if the initializer
reads the disc or does not return to the probe sentinel.
"""
import argparse
import json
import struct
from pathlib import Path

from pack_stage_state import ROOT, load
from pce_gfx import vce_word_to_rgb
from pce_system import PCESystem
from render_pce_state import render_background


STATE = ROOT / 'states' / (
    'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.stg1a.mc1')
SYSCARD = Path(r'H:\mednafen-1.32.1-win64\syscard3.pce')
RETURN_PC = 0x7FFF
ENTRY_PC = 0x42A3
ROOM3_EXIT_DISPATCH_PC = 0xCE9E
ROOM_INDEX = 0x2379


class NullDisc:
    def __init__(self):
        self.reads = []

    def read_sector(self, sector):
        self.reads.append(sector)
        return bytes(2048)


def u16(data):
    return int.from_bytes(data[:2], 'little')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spawn', nargs=2, type=int, metavar=('X','Y'))
    parser.add_argument('--room', type=int)
    parser.add_argument('--sector', type=int, choices=range(304,665,40),
                        help='Load a different local STG block before running the initializer')
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--syscard', type=Path, default=SYSCARD)
    parser.add_argument('--out-dir', type=Path,
                        default=ROOT / 'build/stg1a-review-20261203/runtime-rooms')
    parser.add_argument('--max-steps', type=int, default=200_000)
    args = parser.parse_args()

    state = load(args.state)
    if args.sector:
        from cd_data import read_mode1_user_sectors
        track = (ROOT/'build/extracted/data/track_02.bin').read_bytes()
        block = read_mode1_user_sectors(track, args.sector, 40)
        if block[:3] != b'STG' or not 1 <= block[17] <= 16:
            parser.error('unexpected stage block header')
        state['CDRAM'] = state['CDRAM'][:0xa000] + block[:0x6000]
        state['VRAM'] = bytes(0x2000) + block[0x6000:]
    elif state['CDRAM'][0xA000:0xA005] != b'STG1A' or state['CDRAM'][0xA011] != 4:
        parser.error('input save must contain the four-room STG1A block')
    if not args.syscard.is_file():
        parser.error(f'System Card ROM not found: {args.syscard}')
    args.out_dir.mkdir(parents=True, exist_ok=True)

    syscard = args.syscard.read_bytes()
    palette_raw = state['CDRAM'][0xA264:0xA264 + 512]
    if len(palette_raw) != 512:
        parser.error('STG1A retail palette is missing at CDRAM+$A264')
    colors = [vce_word_to_rgb(value) for value, in
              struct.iter_unpack('<H', palette_raw)]
    static_vram = state['VRAM']
    report = []

    for room in range(state['CDRAM'][0xa011]):
        if args.room is not None and args.room != room:
            continue
        disc = NullDisc()
        emu = PCESystem(disc, verbose=False)
        emu.mem[:len(syscard)] = syscard
        emu.mem[0x100000:0x100000 + len(state['CDRAM'])] = state['CDRAM']
        emu.mem[0x1F0000:0x1F2000] = state['BaseRAM'][:0x2000]
        emu.vram[:] = static_vram
        for i, value in enumerate(struct.unpack('<512H', state['color_table'])):
            emu.cram[i] = value

        register_names = {
            5: 'CR', 6: 'RCR', 7: 'BXR', 8: 'BYR', 9: 'MWR',
            10: 'HSR', 11: 'HDR', 12: 'VSR', 13: 'VDR', 14: 'VCR',
            15: 'DCR', 16: 'SOUR', 17: 'DESR', 18: 'LENR', 19: 'SATB',
        }
        for index, name in register_names.items():
            if name in state:
                emu.regs[index] = u16(state[name])
        emu.mawr, emu.marr = u16(state['MAWR']), u16(state['MARR'])

        cpu = emu.cpu
        cpu.pc = u16(state['PC'])
        cpu.a, cpu.x, cpu.y, cpu.sp = (
            state[name][0] for name in ('A', 'X', 'Y', 'S'))
        p = state['P'][0]
        cpu.fN, cpu.fV, cpu.fD = (p >> 7) & 1, (p >> 6) & 1, (p >> 3) & 1
        cpu.fI, cpu.fZ, cpu.fC = (p >> 2) & 1, (p >> 1) & 1, p & 1
        cpu.mpr = list(state['MPR'])
        emu._bios_enabled = False

        if args.spawn:
            addr = 0x10a018 + room*8
            emu.mem[addr:addr+2] = bytes(args.spawn)
        emu.mem[0x1F0000 + (ROOM_INDEX - 0x2000)] = room
        # RTS pops $7FFE and resumes at the sentinel $7FFF.
        cpu.sp = 0xFD
        emu.mem[0x1F0100 + 0xFE] = (RETURN_PC - 1) & 0xFF
        emu.mem[0x1F0100 + 0xFF] = (RETURN_PC - 1) >> 8
        cpu.pc = ENTRY_PC
        steps = 0
        while cpu.pc not in (RETURN_PC, ROOM3_EXIT_DISPATCH_PC) and \
                steps < args.max_steps:
            cpu.step()
            emu.steps += 1
            steps += 1

        vram = bytes(emu.vram)
        baseram = bytes(emu.mem[0x1F0000:0x1F2000])
        vram_path = args.out_dir / f'room{room}.vram.bin'
        baseram_path = args.out_dir / f'room{room}.baseram.bin'
        png_path = args.out_dir / f'room{room}.png'
        vram_path.write_bytes(vram)
        baseram_path.write_bytes(baseram)
        scroll_x, scroll_y = emu.regs[7] & 0x3FF, emu.regs[8] & 0x1FF
        image, _ = render_background(vram, colors, scroll_x, scroll_y)
        image.save(png_path)

        base_bat = struct.unpack('<4096H', static_vram[:0x2000])
        live_bat = struct.unpack('<4096H', vram[:0x2000])
        changed = [i for i, (a, b) in enumerate(zip(base_bat, live_bat))
                   if a != b]
        descriptor = list(state['CDRAM'][0xA014 + room * 8:
                                         0xA014 + (room + 1) * 8])
        record = {
            'room': room,
            'steps': steps,
            'returned': cpu.pc == RETURN_PC,
            'exit_dispatch': cpu.pc == ROOM3_EXIT_DISPATCH_PC,
            'stop_reason': ('room3_exit_dispatch' if
                            cpu.pc == ROOM3_EXIT_DISPATCH_PC else 'rts'),
            'final_pc': f'{cpu.pc:04X}',
            'mpr': [f'{value:02X}' for value in cpu.mpr],
            'disc_reads': disc.reads,
            'descriptor': descriptor,
            'spawn': descriptor[4:6],
            'exit': descriptor[6:8],
            'vdc_scroll': [scroll_x, scroll_y],
            'bat_changed_words': len(changed),
            'bat_first_changed': changed[:16],
            'artifacts': [str(vram_path), str(baseram_path), str(png_path)],
        }
        if cpu.pc not in (RETURN_PC, ROOM3_EXIT_DISPATCH_PC) or disc.reads:
            raise RuntimeError(f'room {room} did not initialize cleanly: {record}')
        report.append(record)
        print(json.dumps(record))

    report_path = args.out_dir / 'report.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {report_path}')


if __name__ == '__main__':
    main()
