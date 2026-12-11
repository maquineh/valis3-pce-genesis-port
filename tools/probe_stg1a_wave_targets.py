"""Trace PCE II through STG1A and challenge each observed actor with its wave."""

import argparse
import json
from pathlib import Path

from pce_state import decompress, parse
from probe_stg1a_actor_pool import active_actors
from probe_stg1a_event_objects import make_system
from probe_stg1a_stream import STATE, SYSCARD, initialize_room, write_u16, write_work
from probe_stg1a_type2_combat import call_until, read_u16
from probe_stg1a_type2_encounter import SOUND_CALL_SKIPS, call_source_frame_with_sound_skips


WAVE_SCAN = 0xC41C
PSG_SKIPS = SOUND_CALL_SKIPS | {0x605E: 0x6061}
SHOT = 9
ROUTES = (510, 120, 1040, 1300)


def pad(emu, edge, held):
    emu.cpu.zp_write(0x22, edge)
    emu.cpu.zp_write(0x23, held)
    write_work(emu, 0x3039, edge)
    write_work(emu, 0x303A, held)


def actor_status(emu, slot):
    return {
        'hp': read_u16(emu, 0x26F9 + slot, 0x2712 + slot),
        'hit_timer': emu.read(0x24EC + slot),
        'state': emu.read(0x26E0 + slot),
        'frame': emu.read(0x246F + slot),
        'active_flags': emu.read(0x23D9 + slot),
        'class_flags': emu.read(0x23F2 + slot),
        'wave_contacts': emu.read(0x2906 + slot),
    }


def capture_room(state, syscard, room, press, wait_in_area_two=False):
    emu = make_system(state, syscard)
    initialize_room(emu, room)
    discovered = {}
    moments = []
    shot_updates = 0
    steps = 0
    updates = 260 if wait_in_area_two else ROUTES[room]
    for update in range(1, updates + 1):
        held = 0 if room == 2 or wait_in_area_two else 0x20
        if room == 3 and update > 141:
            held = 0x80 if update <= 180 else 0
        edge = 2 if press and update % 31 == 10 else 0
        pad(emu, edge, held)
        returned, count, _ = call_source_frame_with_sound_skips(emu)
        assert returned
        steps += count
        if emu.read(0x2379) != room:
            break
        shot_updates += any(emu.read(0x2A16 + slot) for slot in range(10))
        actors = active_actors(emu)
        for actor in actors:
            key = (actor['type'], actor['slot'], actor['class_flags'])
            if key not in discovered:
                discovered[key] = (update, bytes(emu.mem[0x1F0000:0x1F2000]))
        moments.append([update, emu.read(0x238D),
                        [[a['type'], a['slot'], a['x_12_4_raw'], a['y_12_4_raw'], actor_status(emu, a['slot'])]
                         for a in actors]])
    return discovered, {'pce_ii': press, 'source_updates': update, 'cpu_steps': steps,
                        'weapon_slot_active_updates': shot_updates, 'frames': moments}


def sample_real_wave(state, syscard):
    emu = make_system(state, syscard)
    initialize_room(emu, 3)
    for update in range(1, 318):
        held = 0x20 if update <= 141 or update == 309 else 0x80 if update <= 180 else 0
        pad(emu, 2 if update == 317 else 0, held)
        call_source_frame_with_sound_skips(emu)
    result = {address: emu.read(address + SHOT) for address in (0x2A16, 0x2AAF, 0x2A49, 0x2E78, 0x2EAB)}
    assert result == {0x2A16: 255, 0x2AAF: 0, 0x2A49: 3, 0x2E78: 2, 0x2EAB: 22}, result
    return result


def challenge(state, syscard, live_ram, slot, wave, expand):
    emu = make_system(state, syscard)
    emu.mem[0x1F0000:0x1F2000] = live_ram
    if expand:
        emu.cpu.zp_write(0x21, emu.cpu.zp_read(0x21) | 0x80)
    for index in range(17):
        write_work(emu, 0x2A16 + index, 0)
    for address, value in wave.items():
        write_work(emu, address + SHOT, value)
    x = read_u16(emu, 0x28D4 + slot, 0x28ED + slot)
    y = read_u16(emu, 0x28A2 + slot, 0x28BB + slot)
    write_u16(emu, 0x2DAC + SHOT, 0x2DDF + SHOT, x)
    write_u16(emu, 0x2E12 + SHOT, 0x2E45 + SHOT, y)
    before = actor_status(emu, slot)
    visited = []
    step = emu.cpu.step

    def track():
        if emu.cpu.pc in (0xC423, 0xC428, 0xC446, 0xC795) and emu.cpu.x == slot:
            visited.append(f'${emu.cpu.pc:04X}')
        step()

    emu.cpu.step = track
    call_until(emu, WAVE_SCAN, set(), skips=PSG_SKIPS)
    return {'room_flags': emu.cpu.zp_read(0x21), 'scan_expanded': expand,
            'aligned_wave_q4': [x, y], 'visited': visited, 'before': before,
            'after': actor_status(emu, slot)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, default=STATE)
    parser.add_argument('--syscard', type=Path, default=SYSCARD)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--area', type=int, choices=range(1, 5), help='only run the selected area')
    args = parser.parse_args()
    state = parse(decompress(str(args.state)))
    assert state['CDRAM'][2][0xA000:0xA005] == b'STG1A'
    syscard = args.syscard.read_bytes()
    wave = sample_real_wave(state, syscard)
    report = {'weapon_routine': '$C41C', 'real_charged_wave': {hex(k): v for k, v in wave.items()},
              'routes': {}, 'aligned_cases': []}
    rooms = range(4) if args.area is None else (args.area - 1,)
    for room in rooms:
        baseline, neutral = capture_room(state, syscard, room, False)
        if room == 3:
            report['routes'][room + 1] = {'control': neutral}
        else:
            pressed, action = capture_room(state, syscard, room, True)
            report['routes'][room + 1] = {'control': neutral, 'button_ii': action}
            for key, value in pressed.items():
                baseline.setdefault(key, value)
        if room == 1:
            for name, press in (('control_wait', False), ('button_ii_wait', True)):
                observed, route = capture_room(state, syscard, room, press, wait_in_area_two=True)
                report['routes'][room + 1][name] = route
                for key, value in observed.items():
                    baseline.setdefault(key, value)
        print(f'PCE area {room + 1}: {list(baseline)}', flush=True)
        for (kind, slot, _), (update, live) in baseline.items():
            result = {'area': room + 1, 'type': kind, 'slot': slot, 'observed_update': update,
                      'native_scan': challenge(state, syscard, live, slot, wave, False)}
            if slot >= 16:
                result['expanded_scan'] = challenge(state, syscard, live, slot, wave, True)
            report['aligned_cases'].append(result)
    if 3 in rooms:
        assert any(case['type'] == 2 and case['native_scan']['after']['hp'] < case['native_scan']['before']['hp']
                   for case in report['aligned_cases']), 'positive control failed'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
