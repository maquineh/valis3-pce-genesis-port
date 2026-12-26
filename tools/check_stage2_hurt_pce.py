"""Replay three native STG2A impacts from local pow232 Beetle PCE Fast states."""
import argparse
import ctypes as ct
import sys
from pathlib import Path

import test_megacd_libretro as gx
from pce_state import decompress, parse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('states', 'core', 'system', 'cue', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    cases = (('s0885.bin', 90), ('s0195.bin', 83), ('s1140.bin', 80))
    length = 48
    core = buf = None
    start = offset = 0
    rows = []

    def before(lib, frame):
        nonlocal core, buf, start, offset
        case, t = divmod(frame, length)
        if t:
            return
        core = lib
        for fn in (core.retro_serialize, core.retro_unserialize):
            fn.argtypes = [ct.c_void_p, ct.c_size_t]
            fn.restype = ct.c_bool
        core.retro_serialize_size.restype = ct.c_size_t
        name, timer = cases[case]
        raw = decompress(args.states/name)
        fields = parse(raw)
        assert b'STG2A' in raw and fields['MPR'][2][4:7] == bytes([0x82, 0x85, 0x83])
        ram = fields['BaseRAM'][2]
        assert ram[0x4eb] == timer
        start = ram[0x568] + ram[0x581]*256
        assert core.retro_unserialize(ct.create_string_buffer(raw), len(raw))
        buf = ct.create_string_buffer(core.retro_serialize_size())
        assert core.retro_serialize(buf, len(buf))
        offset = parse(buf.raw)['BaseRAM'][0]

    def after(frame, image):
        case, t = divmod(frame, length)
        name, timer = cases[case]
        assert core.retro_serialize(buf, len(buf))
        ram = buf[offset:offset+8192]
        x = ram[0x568] + ram[0x581]*256
        y = ram[0x536] + ram[0x54f]*256
        age = 90-timer+t
        pose = ram[0x46e]
        rows.append((name, age, x, y, ram[0x4eb], ram[0x4b9], ram[0x43c], pose, ram[0x38d]))
        assert ram[0x4eb] == 89-age
        if age <= 30:
            assert x == start-16*(t+1), rows[-1]
            assert ram[0x4b9] == 240
        if age < 30:
            assert ram[0x43c] == 10
            assert pose == (25 if age<6 else 23 if age<12 else 22 if age<18 else 8)
        if age == 30:
            assert ram[0x43c] != 10

    sys.argv = ['hurt', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--no-audio-file', '--frames', str(length*len(cases))]
    for i in range(len(cases)):
        sys.argv.extend(['--event', f'{length*i}:right:{length}'])
        for t in (4, 18, 32):
            sys.argv.extend(['--event', f'{length*i+t}:b:1'])
    gx.main(before_frame=before, after_frame=after, frontend_variables=False)
    assert len(rows) == length*len(cases)
    with (args.output/'hurt.csv').open('w') as out:
        print('state,age,x_q4,y_q4,invulnerable,vx_raw,action,pose,hp', file=out)
        for row in rows:
            print(*row, sep=',', file=out)
    print(len(rows), 'frames verified')


if __name__ == '__main__':
    main()
