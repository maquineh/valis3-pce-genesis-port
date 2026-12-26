"""Controlled Genesis Plus GX checks for Stage 2 rewards and sword hits."""
import argparse
import ctypes as ct
import re
import sys
from pathlib import Path
import numpy as np
import test_megacd_libretro as gx


def main():
    parser = argparse.ArgumentParser()
    for name in ('core', 'cue', 'system', 'output', 'artifacts'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--pal', action='store_true')
    args = parser.parse_args()
    sym = (args.artifacts/'build/stage2.mmd.elf.sym').read_text()
    addr = {name: int(a, 16) & 65535 for a, name in
            re.findall(r'(?m)^([0-9a-f]+) [ABb] (\w+)$', sym)}
    ram = peak = 0
    errors = []

    def byte(name, i=0):
        return ct.c_uint8.from_address(ram+((addr[name]+i)^1))

    def words(name, *values):
        for i, v in enumerate(values):
            ct.c_uint16.from_address(ram+addr[name]+2*i).value = v

    def stats():
        return [byte('campaign_items', i).value for i in range(6)]

    # Ten prepared drops, three real hits on star 87 and six enemy hits.
    # Last reachable star center, then one pixel beyond it, in both directions.
    ranges = [(power, full, sign, miss)
              for power in (1, 2, 3) for full in (False, True)
              for sign in (1, -1) for miss in (0, 1)]
    timing_start = 19 + len(ranges)
    cooldown, charge = (20, 36) if args.pal else (24, 43)
    gaps = [cooldown-1, cooldown, charge-1, charge]
    total = timing_start + len(gaps)
    start, interval = 2520, 55
    def before(core, n):
        nonlocal ram
        if n < start:
            return
        ram = core.retro_get_memory_data(2)
        case, tick = divmod(n-start, interval)
        if case >= timing_start:
            words('stage_player', 2816, 88, 0, 0)
            byte('stage_combat', 1).value = 100
            if tick == 4:
                byte('campaign_items', 2).value = 1
                byte('stage_combat', 2).value = 0
                byte('sword_charge').value = charge
            return
        if case >= 19:
            power, full, sign, miss = ranges[case-19]
            distance = 26 + 16*power + 32*full + miss
            words('stage_player', 2816-sign*distance, 88, 0, 0)
            byte('stage_combat', 1).value = 100
            # Isolate the star from plants that otherwise intercept the wave.
            for i in range(12):
                byte('stage_enemies', 12*i+8).value = 0
            # Allow the camera stream to settle after repositioning.
            if tick != 4:
                return
            byte('stage_combat', 2).value = 0
            byte('stage_combat', 3).value = int(sign > 0)
            byte('campaign_items', 2).value = power
            byte('campaign_items', 12).value = 0
            byte('campaign_items', 13).value = 0
            byte('drop_ticks', 15).value = 0
            byte('stage_enemies', 9).value = 0
            byte('sword_charge').value = (36 if args.pal else 43) if full else 0
            return
        if tick > 3:
            return
        words('stage_player', 2798 if 10 <= case < 13 and not tick else 2816, 88, 0, 0)
        byte('stage_combat', 1).value = 100
        if tick:
            return
        power = 1 if case < 10 else case-9 if case < 13 else 1+(case-13)//2
        for i, v in enumerate([6, 8, power, 0, 255, 3]):
            byte('campaign_items', i).value = v
        for i, v in enumerate([6, 100, 0, 1, 0, 0, 0]):
            byte('stage_combat', i).value = v
        byte('campaign_items', 12).value = 0
        byte('campaign_items', 13).value = 0
        byte('drop_ticks', 15).value = 200 if case < 10 else 0
        if case < 10:
            byte('drop_kind', 15).value = case
        if 10 <= case <= 12:
            # The storm head at star height can consume a shot before the box.
            for i in range(12):
                byte('stage_enemies', 12*i+8).value = 0
        if case >= 13:
            byte('sword_charge').value = (36 if args.pal else 43) if case%2 == 0 else 0
            words('stage_enemies', 2836, 88, 2820, 2850)
            for i, v in enumerate([12, 1, 1, 0]):
                byte('stage_enemies', 8+i).value = v

    def after(n, image):
        nonlocal peak
        if n < start:
            return
        case, tick = divmod(n-start, interval)
        w, h, pitch, fmt, raw = image
        px = np.ndarray((h, w), '<u2', raw, strides=(pitch, 2))
        peak = max(peak, np.count_nonzero(np.bincount(px.ravel())))
        if case in (39, 41) and tick == 24:
            gx.write_png(args.output/('wave-right.png' if case == 39 else 'wave-left.png'), image)
        if tick == 49 and case in (9, 10, 11):
            tip = 40 + np.flatnonzero(px[32, 40:176])[-1]
            if tip != 127 + 24*(case-9):
                errors.append(("HUD", case, tip))
            gx.write_png(args.output/f'power-{case-8}.png', image)
        if tick == 0 and 10 <= case <= 12:
            if stats()[2] != case-9 or not byte('drop_ticks', 15).value:
                errors.append(('star', case, stats(), byte('drop_ticks', 15).value))
        if tick == 2 and case < 13:
            expected = [6, 8, 1, 0, 255, 3]
            index, value = [(0,10),(0,22),(1,10),(1,16),(2,2),(3,1),(5,4),
                            (4,7),(4,8),(4,9),(2,2),(2,3),(1,10)][case]
            expected[index] = value
            if case == 12:
                expected[2] = 3
            if stats() != expected:
                errors.append((case, stats(), expected))
        if case >= timing_start:
            gap = gaps[case-timing_start]
            if tick == 4 + gap:
                actual = (byte('sword_charge').value, byte('waves', 6).value)
                expected = (gap, 3) if gap < cooldown else (0, 2 + int(gap >= charge))
                if actual != expected:
                    errors.append(('timing', gap, actual, expected))
        elif case >= 19 and tick >= 4:
            power, full, sign, miss = ranges[case-19]
            steps = tick-3 + ((tick-3)//5 if args.pal else 0)
            opened = bool(byte('drop_ticks', 15).value)
            if opened != (not miss and steps >= 8*power + 16*full):
                errors.append(('range', ranges[case-19], tick, opened))
        if tick in (0, 12) and 13 <= case < 19:
            damage = 12-byte('stage_enemies', 8).value
            if damage != [2,3,3,4,4,6][case-13]:
                errors.append(('damage', case, damage))

    sys.argv = ['powerups','--core',str(args.core),'--system',str(args.system),
                '--cue',str(args.cue),'--output',str(args.output),'--script-only',
                '--frames',str(start+total*interval),'--no-audio-file','--expect-video',
                'pal' if args.pal else 'ntsc']
    for event in ['600:start:4','2100:right:4','2250:start:4'] + [
            f'{start+i*interval+(4 if i >= 19 else 0)}:a:1' for i in range(10,total)] + [
            f'{start+(timing_start+i)*interval+4+gap}:a:1' for i,gap in enumerate(gaps)]:
        sys.argv.extend(['--event',event])
    gx.main(before_frame=before,after_frame=after)
    print('Peak colors', peak, 'range cases', len(ranges), 'gaps', gaps, 'errors', errors[:12])
    assert 0 < peak <= 61 and not errors


if __name__ == '__main__':
    main()

