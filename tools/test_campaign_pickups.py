"""Check pickups on real Sega CD modules and the resident inventory at exits."""

import argparse
import ctypes as ct
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import test_megacd_libretro as harness
from test_title_menu_integration import save_records


MODULES = {3: 'stage2', 7: 'stage2a2', 4: 'stage2b', 6: 'stage2c', 5: 'stage3a',
           8: 'stage2cg', 9: 'stage2cb', 10: 'stage4a', 11: 'stage1a', 12: 'stage4ax',
           20: 'stg2boss'}
MENU = list(MODULES)
STATS = ('hp', 'mana', 'power', 'speed', 'magic', 'lives')


def symbols(build, name):
    return {symbol: int(address, 16) & 65535 for address, symbol in re.findall(
        r'^([0-9a-fA-F]+) [bB] (\w+)$', (build / f'{name}.mmd.elf.sym').read_text(), re.M)}


def check_cold_boot(args, kernel, coast, saved):
    bram_name = 'scd_E.brm' if args.pal else 'scd_U.brm'
    bram = (args.output / bram_name).read_bytes()
    records = [o for o, v in save_records(bram) if v == 3]
    assert len(records) == 2, records
    first, second = records
    delta = (int.from_bytes(bram[second + 10:second + 12], 'big') -
             int.from_bytes(bram[first + 10:first + 12], 'big')) & 65535
    newest, older = (second, first) if 0 < delta < 32768 else (first, second)
    inventory = kernel['campaign_items']
    initial = {'hp': 24, 'mana': 0, 'power': 1, 'speed': 0, 'magic': 255, 'lives': 3,
               'collected': [0] * 21}

    def decode(offset):
        scene, positioned, x, y, _ = struct.unpack_from('>BBHHH', bram, offset + 4)
        assert positioned
        values = dict(zip(STATS, bram[offset + 12:offset + 18]))
        masks = list(struct.unpack_from('>21H', bram, offset + 18))
        return {'scene': scene, 'position': [x, y], **values, 'collected': masks}

    def read_ram(out, frame):
        ram = (out / ('ram_%04d.bin' % frame)).read_bytes()
        values = {key: ram[(inventory + i) ^ 1] for i, key in enumerate(STATS)}
        masks = list(struct.unpack_from('<21H', ram, inventory + 6))
        return ram, {**values, 'collected': masks}

    auto = decode(older)
    assert decode(newest) == saved, (decode(newest), saved)
    assert auto == {**saved, 'position': [32, 160]} and auto != saved, auto
    report = {'video': 'PAL' if args.pal else 'NTSC', 'bram': bram_name,
              'manual_checkpoint': saved, 'transition_checkpoint': auto}

    for name, expected in (('continue', saved), ('fallback', auto)):
        out = args.output / name
        save_dir = args.output
        if name == 'fallback':
            save_dir = args.output / 'damaged-save'
            save_dir.mkdir()
            damaged = bytearray(bram)
            damaged[newest + 12] ^= 1
            (save_dir / bram_name).write_bytes(damaged)

        command = [sys.executable, str(Path(harness.__file__).resolve()),
                   '--core', str(args.core), '--system', str(args.system), '--cue', str(args.cue),
                   '--output', str(out), '--save-dir', str(save_dir), '--frames', '2470',
                   '--script-only', '--no-audio-file', '--capture-ram', '2200', '--capture-ram', '2390',
                   '--event', '600:start:4', '--event', '2230:down:4', '--event', '2270:start:4']
        if args.pal:
            command += ['--expect-video', 'pal']
        if name == 'continue':
            command += ['--event', '2400:right:44', '--event', '2420:a:4', '--capture-ram', '2443']
        subprocess.run(command, check=True)
        _, before = read_ram(out, 2200)
        assert before == initial, before
        ram, restored = read_ram(out, 2390)
        restored.update(scene=ram[kernel['next_module'] ^ 1],
                        position=list(struct.unpack_from('<HH', ram, coast['stage_player'])))
        assert restored == expected, (name, restored, expected)
        report[name] = {'before_continue': before, 'restored': restored}
        if name == 'continue':
            ram, after_walk = read_ram(out, 2443)
            x = struct.unpack_from('<H', ram, coast['stage_player'])[0]
            assert x >= 104 and ram[coast['drop_ticks'] ^ 1] == 0, x
            assert after_walk['collected'] == saved['collected'] and after_walk['mana'] == saved['mana']
            report[name]['after_revisiting_crate'] = {'x': x, **after_walk}
        print('PASS: cold boot', name, restored, flush=True)
    (args.output / 'reboot.json').write_text(json.dumps(report, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--' + option, type=Path, required=True)
    parser.add_argument('--pal', action='store_true', help='require PAL timing and European BRAM')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--scene', type=int, choices=(8, 9, 10, 11, 12),
                      help='check an alternate stage selected from the menu')
    mode.add_argument('--save-and-reboot', action='store_true',
                      help='save the completed route and restore it from BRAM in a fresh process')
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    build = args.artifacts / 'build'
    kernel = symbols(build, 'ipx')
    assert kernel['next_module'] == 0xf500
    inventory = kernel['campaign_items']
    local = {scene: symbols(build, module) for scene, module in MODULES.items()}
    stages = [args.scene] if args.scene else [3, 7, 4, 6, 20, 5, 3]
    want = {
        # An attack opens the crate first. The next action overlaps the drop.
        3: (('open', 0, 80, 160, {}), ('take', 0, 104, 160, {'power': 2}),
            ('heal', 1, 172, 160, {'hp': 14}), ('take', 2, 272, 160, {'mana': 2})),
        7: (('open', 0, 88, 172, {}), ('take', 0, 112, 172, {'speed': 1})),
        4: (('take', 0, 88, 128, {'magic': 7}), ('take', 1, 160, 128, {'mana': 4}),
            ('cast', 0, 88, 128, {'mana': 0}), ('take', 2, 288, 128, {'lives': 4})),
        6: (('take', 0, 140, 50, {'magic': 8}), ('take', 2, 352, 50, {'mana': 8})),
        20: (('take', 0, 80, 160, {'hp': 24}), ('take', 2, 136, 160, {'magic': 9})),
        5: (('open', 0, 56, 160, {}), ('take', 0, 80, 160, {'power': 3}),
            ('take', 1, 104, 160, {'lives': 5})),
        8: (('take', 0, 88, 120, {'mana': 2}),),
        9: (('open', 0, 64, 160, {}), ('take', 0, 88, 160, {'speed': 1})),
        10: (('take', 0, 88, 128, {'mana': 8}), ('take', 1, 128, 128, {'magic': 9}),
             ('cast', 0, 128, 128, {'mana': 2})),
    }
    exits = {3: (996, 160), 7: (490, 108), 4: (490, 128), 6: (996, 50), 5: (497, 160)}

    core = ct.CDLL(str(args.core.resolve()))
    core.retro_get_memory_data.argtypes = [ct.c_uint]
    core.retro_get_memory_data.restype = ct.c_void_p
    core.retro_serialize_size.restype = ct.c_size_t
    core.retro_serialize.argtypes = [ct.c_void_p, ct.c_size_t]
    core.retro_serialize.restype = ct.c_bool
    trace, visited, buttons = [], [], set()
    departed = None
    active = None
    action_frame = item_index = 0
    save_frame = None
    saved = None

    def memory():
        return (ct.c_ubyte * 65536).from_address(core.retro_get_memory_data(2))

    def byte(ram, address):
        return ram[address ^ 1]

    def stats(ram):
        return {key: byte(ram, inventory + i) for i, key in enumerate(STATS)}

    def collected(ram, scene):
        return struct.unpack_from('<H', ram, inventory + 6 + 2 * scene)[0]

    def stage_ready(ram, scene):
        if scene not in local or byte(ram, local[scene]['pickup_scene']) != scene:
            return False
        return byte(ram, kernel['next_module']) == scene

    def check_tiles(scene):
        data = ct.create_string_buffer(core.retro_serialize_size())
        assert core.retro_serialize(data, len(data))
        regs = data.raw[0x22525:0x22545]
        assert regs[1] & 0x40, 'the scene display is enabled'
        tile = 1216 if scene == 11 else 960
        start = 0x12425 + tile * 32
        glyph = bytes.fromhex('000000000f0000000f000000ff0f00ff')
        assert data.raw[start:start + len(glyph)] == glyph, ('pickup glyph in VRAM', scene)

    def before_frame(_, frame):
        nonlocal active, action_frame, item_index, departed, save_frame, saved
        buttons.clear()
        menu_pulses = [2100 + 16 * i for i in range(MENU.index(stages[0]) + 1)]
        if any(start <= frame < start + 4 for start in (600, 2350)):
            buttons.add(3)
        if any(start <= frame < start + 4 for start in menu_pulses):
            buttons.add(7)
        if frame < 2390 or len(visited) > len(stages):
            return
        ram = memory()
        scene = byte(ram, kernel['next_module'])
        if not stage_ready(ram, scene):
            return
        if not visited or visited[-1] != scene:
            assert scene == stages[len(visited)], (scene, visited)
            entered = stats(ram)
            if departed is not None:
                assert entered == departed, (scene, departed, entered)
                hp_symbol = 'player_hp' if scene == 20 else 'stage_combat'
                assert byte(ram, local[scene][hp_symbol]) == entered['hp']
            visited.append(scene)
            item_index = 0
            active = None
            trace.append({'frame': frame, 'entry': scene, **entered})
        if not args.scene and len(visited) == len(stages):
            assert collected(ram, 3) == 7
            if args.save_and_reboot and saved is None:
                if save_frame is None:
                    save_frame = frame + 40
                if frame < save_frame - 18:
                    buttons.add(7)
                elif frame == save_frame:
                    position = list(struct.unpack_from('<HH', ram, local[scene]['stage_player']))
                    saved = {'scene': scene, 'position': position, **stats(ram),
                             'collected': [collected(ram, i) for i in range(21)]}
                    buttons.add(3)
            return
        if args.scene and any('collected_mask' in entry for entry in trace):
            return
        if scene in (11, 12):
            mask = collected(ram, scene)
            if mask:
                check_tiles(scene)
                trace.append({'frame': frame, 'scene': scene, 'collected_mask': mask, **stats(ram)})
            else:
                buttons.add(7)
            return
        addresses = local[scene]
        if scene == 20 and struct.unpack_from('<H', ram, addresses['intro_tick'])[0] < 1022:
            return
        actions = want.get(scene, ())
        if active is None:
            action_frame = frame
            if args.scene and item_index == len(actions):
                mask = collected(ram, scene)
                assert mask, scene
                trace.append({'frame': frame, 'scene': scene, 'collected_mask': mask, **stats(ram)})
                return
            active = actions[item_index] if item_index < len(actions) else ('exit', 0, 0, 0, {})
            kind, index, x, y, _ = active
            if kind == 'exit':
                departed = stats(ram)
                if scene == 20:
                    ram[addresses['boss_hp'] ^ 1] = 0
                    ram[addresses['boss_clear'] ^ 1] = 1
                    ram[addresses['boss_clear_timer'] ^ 1] = 119
                    return
                x, y = exits[scene]
            struct.pack_into('<HHh', ram, addresses['stage_player'], x, y, 0)
            if scene != 20:
                base = addresses['stage_combat']
                ram[(base + 1) ^ 1] = 60
                ram[(base + 2) ^ 1] = 0
                ram[(base + 3) ^ 1] = 1
                if kind == 'heal':
                    ram[base ^ 1] = 10
            if kind == 'open':
                buttons.add(8)
            elif kind == 'cast':
                buttons.update((4, 8))
        kind, index, _, _, expected = active
        if kind == 'exit':
            if not args.scene:
                assert frame - action_frame < 150, ('exit', scene, stats(ram))
                if scene != 20:
                    for enemy in range(2):
                        base = addresses['stage_enemies'] + 12 * enemy
                        ram[(base + 8) ^ 1] = ram[(base + 9) ^ 1] = 0
            return
        if frame == action_frame:
            return
        state = stats(ram)
        ready = (byte(ram, addresses['drop_ticks'] + index) > 0 if kind == 'open'
                 else state.get('mana') == expected['mana'] if kind == 'cast'
                 else bool(collected(ram, scene) & (1 << index)))
        if not ready:
            if kind in ('open', 'cast') and (frame - action_frame) % 24 == 0:
                buttons.add(8)
                if kind == 'cast': buttons.add(4)
            assert frame - action_frame < 120, (scene, active, state, collected(ram, scene))
            return
        assert all(state[key] == value for key, value in expected.items()), (scene, active, state)
        check_tiles(scene)
        trace.append({'frame': frame, 'scene': scene, 'pickup': kind, 'index': index, **state})
        item_index += 1
        active = None

    harness.event_pressed = lambda _, __, button: button in buttons
    sys.argv = [sys.argv[0], '--core', str(args.core.resolve()), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--frames', '7200',
                '--script-only', '--no-audio-file']
    if args.pal:
        sys.argv += ['--expect-video', 'pal']
    try:
        harness.main(before_frame=before_frame)
    finally:
        (args.output / 'campaign.json').write_text(json.dumps(trace, indent=2) + '\n')
    assert visited == stages and (not args.scene or any('collected_mask' in event for event in trace)), trace
    print('PASS: pickups and campaign inventory', visited, trace[-1])
    if args.save_and_reboot:
        assert saved and saved['position'] != [32, 160]
        check_cold_boot(args, kernel, local[3], saved)


if __name__ == '__main__':
    main()
