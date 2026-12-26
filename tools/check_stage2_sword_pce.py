"""Replay STG2A sword boundaries with Beetle PCE Fast and a local coast state."""
import argparse
import ctypes as ct
from pathlib import Path
import sys

from pce_state import decompress, parse
import test_megacd_libretro as harness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'state', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    # pow232/s0840.bin has Yuko moving right, clear space ahead and no active shot.
    raw = decompress(args.state)
    base = parse(raw)['BaseRAM'][0]
    assert raw[base+0x38c] == 0 and b'STG2A' in raw
    trials = [(level, gap) for level in range(3) for gap in (23, 24, 42, 43)]
    length, launch = 130, 40
    checked = []
    core = buf = None
    offset = 0

    def before(lib, frame):
        nonlocal core, buf, offset
        case, t = divmod(frame, length)
        if t:
            return
        core = lib
        for fn in (core.retro_unserialize, core.retro_serialize):
            fn.argtypes = [ct.c_void_p, ct.c_size_t]
            fn.restype = ct.c_bool
        core.retro_serialize_size.restype = ct.c_size_t
        data = bytearray(raw)
        data[base+0x38c] = trials[case][0]
        assert core.retro_unserialize(ct.create_string_buffer(bytes(data)), len(data))
        buf = ct.create_string_buffer(core.retro_serialize_size())
        assert core.retro_serialize(buf, len(buf))
        offset = parse(buf.raw)['BaseRAM'][0]

    def after(frame, image):
        case, t = divmod(frame, length)
        level, gap = trials[case]
        if t < launch:
            return
        assert core.retro_serialize(buf, len(buf))
        ram = buf[offset:offset+8192]
        elapsed = t-launch
        second = elapsed >= gap and gap >= 24
        full = not second or gap >= 43
        age = elapsed-gap if second else elapsed
        duration = 8*(level+1) + 16*full
        # A second projectile occupies the preceding slot while the first flies.
        slot = -1 if second and gap < 24+8*level else 0
        damage = ((2, 3), (3, 4), (4, 6))[level][full]
        if age < duration:
            x = (ram[0xdb5+slot] + 256*ram[0xde8+slot]) // 16
            actual = (x, ram[0xb84+slot], ram[0xa52+slot])
            expected = (2685+18+age*2, duration-age-1, damage)
            assert actual == expected, (level+1, gap, age, actual, expected)
        if t == length-1:
            checked.append((level+1, gap))

    sys.argv = ['pce-sword', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--no-audio-file', '--frames', str(length*len(trials))]
    for i, (_, gap) in enumerate(trials):
        for t in (launch, launch+gap):
            sys.argv.extend(['--event', f'{i*length+t}:b:1'])
    harness.main(before_frame=before, after_frame=after, frontend_variables=False)
    assert len(checked) == len(trials)
    print('PCE sword (level, gap)', checked)


if __name__ == '__main__':
    main()
