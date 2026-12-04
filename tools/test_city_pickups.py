"""Exercise the city's pickups and inspect the resulting SAT in Genesis Plus GX."""

import argparse
import ctypes as ct
import json
from pathlib import Path
import re
import struct
import sys

import test_megacd_libretro as harness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'symbols', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True)

    symbols = {name: int(address, 16) & 0xffff for address, name in re.findall(
        r'^([0-9a-fA-F]+) [bB] (\w+)$', args.symbols.read_text(), re.M)}
    core = ct.CDLL(str(args.core.resolve()))
    core.retro_get_memory_data.argtypes = [ct.c_uint]
    core.retro_get_memory_data.restype = ct.c_void_p
    core.retro_serialize_size.restype = ct.c_size_t
    core.retro_serialize.argtypes = [ct.c_void_p, ct.c_size_t]
    core.retro_serialize.restype = ct.c_bool

    results = {}
    active = None
    start_frame = 0
    ready = False
    pressed = set()
    game = Path(__file__).resolve().parents[1] / 'game'
    item_tile = int(re.search(r'CITY_ITEM_TILE = (\d+)', (game / 'src/city_items.h').read_text())[1])
    graphics = game / 'src/city_items_res.s'
    packed = bytes.fromhex(''.join(re.findall(r'0x([0-9a-f]{8})', graphics.read_text())))
    tile_words = b''.join(struct.pack('<H', word) for word, in struct.iter_unpack('>H', packed))
    for room_name in ('late', 'boss'):
        room_tiles, = struct.unpack_from('>H', (game / f'res/gfx/city_{room_name}.bin').read_bytes(), 2)
        assert room_tiles <= item_tile and item_tile + len(packed) // 32 <= 700
    cases = iter((
        ('heal and combat', 164, 192, 1, {'hp': 10, 'attack': 9}, {'hp': 14}),
        ('heal is single use', 164, 192, 1, {'hp': 10, 'attack': 0}, {'hp': 10}),
        ('break upgrade box', 96, 192, None, {'attack': 13, 'facing': 1}, {'power_level': 1}),
        ('first power upgrade', 112, 192, 0, {}, {'power_level': 2}),
        ('recover', 318, 176, 2, {'hp': 5}, {'hp': 21}),
        ('break speed box', 364, 176, None, {'attack': 13, 'facing': 1}, {'fast_charge': 0}),
        ('energy speed', 380, 176, 3, {}, {'fast_charge': 1}),
        ('break second upgrade box', 410, 176, None, {'attack': 13, 'facing': 1}, {'power_level': 2}),
        ('second power upgrade', 426, 176, 4, {}, {'power_level': 3}),
        ('normal charging', 32, 192, None, {'fast_charge': 0, 'charge': 0, 'charge_phase': 0}, {'charge': 42}),
        ('fast charging', 32, 192, None, {'fast_charge': 1, 'charge': 0, 'charge_phase': 0}, {'charge': 42}),
        ('extra life', 514, 160, 5, {}, {'lives': 4}),
        ('rooftop exit', 574, 160, None, {}, {}),
        ('fire equipped', 48, 160, 6, {}, {'equipped_magic': 7}),
        ('cast fire', 64, 160, None, {'mana': 10}, {'mana': 6, 'wave_magic': 7}),
        ('small crystal', 168, 160, 7, {'mana': 0}, {'mana': 2}),
        ('break max-level box', 194, 192, None, {'attack': 13, 'facing': 1}, {'power_level': 3}),
        ('max-level box yields MP', 210, 192, 8, {'mana': 0}, {'mana': 2, 'power_level': 3}),
        ('health caps at maximum', 332, 176, 9, {'hp': 20}, {'hp': 24}),
        ('ice replaces fire', 422, 160, 10, {}, {'equipped_magic': 8}),
        ('large crystal', 510, 160, 11, {'mana': 2}, {'mana': 10}),
        ('cast ice', 520, 160, None, {'mana': 10}, {'mana': 7, 'wave_magic': 8}),
        ('thunder replaces ice', 808, 176, 13, {}, {'equipped_magic': 9}),
        ('cast thunder', 800, 176, None, {'mana': 10}, {'mana': 4, 'wave_magic': 9}),
        ('insufficient magic', 800, 176, None, {'mana': 5}, {'mana': 5, 'wave_life': 0}),
        ('magic caps at maximum', 930, 192, 14, {'mana': 22}, {'mana': 24}),
        ('life caps at maximum', 1080, 192, 15, {'lives': 6}, {'lives': 6}),
        ('death restarts with base upgrades', 32, 160, None, {'hp': 0},
         {'hp': 24, 'mana': 0, 'power_level': 1, 'fast_charge': 0, 'lives': 5}),
    ))

    def ram():
        address = core.retro_get_memory_data(2)
        return (ct.c_ubyte * 65536).from_address(address)

    def word(data, name):
        return struct.unpack_from('<H', data, symbols[name])[0]

    def byte(data, name):
        return data[symbols[name] ^ 1]

    def inspect_combat_frame(data):
        buffer = ct.create_string_buffer(core.retro_serialize_size())
        assert core.retro_serialize(buffer, len(buffer))
        state = buffer.raw
        assert state[:16] == b'GENPLUS-GX 1.7.6'
        registers = state[0x22525:0x22545]
        assert registers[12] & 0x81 == 0, 'the city uses H32'
        tile_start = 0x12425 + item_tile * 32
        actual = state[tile_start:tile_start + len(tile_words)]
        if actual != tile_words:
            mismatch = next(i for i, (a, b) in enumerate(zip(actual, tile_words)) if a != b)
            raise AssertionError(('pickup graphics in VRAM', mismatch, actual[mismatch:mismatch + 16].hex(),
                                  tile_words[mismatch:mismatch + 16].hex()))
        base = 0x12425 + registers[5] * 512
        slot, seen, pieces = 0, set(), []
        while True:
            assert slot < 64 and slot not in seen
            seen.add(slot)
            y, size, attr, x = struct.unpack_from('<4H', state, base + slot * 8)
            pieces.append(((x & 511) - 128, (y & 511) - 128, attr & 2047))
            slot = size & 127
            if not slot:
                break
        camera = word(data, 'camera')
        enemy = any(190 <= x + camera <= 245 and 80 < y < 192 and tile < 1024
                    for x, y, tile in pieces)
        flash = any(tile == item_tile + 11 for _, _, tile in pieces)
        removed = all(tile != item_tile for _, _, tile in pieces)
        wave = byte(data, 'wave_life') > 0 and any(1024 <= tile < 1280 for _, _, tile in pieces)
        if not (enemy and flash and removed and wave):
            return None
        return {'sat_entries': len(pieces), 'enemy': enemy, 'pickup_flash': flash,
                'heal_removed': removed, 'sword_wave': wave, 'item_tiles_match_vram': True}

    def before_frame(_, frame):
        nonlocal active, start_frame, ready, pressed
        pressed = {3} if any(start <= frame < start + 4 for start in (600, 2250, 2600)) else set()
        if frame < 2350:
            return
        data = ram()
        if data[0xf501] != 2:
            return
        room = word(data, 'room')
        if not ready:
            if room == 0 and word(data, 'feet') == 192:
                pressed.add(7)
            ready = room == 3 and word(data, 'feet') == 192
        if not ready or active:
            return
        active = next(cases, None)
        if active is None:
            return
        start_frame = frame
        name, x, foot, _, setup, _ = active
        for key, value in {'xpos': x, 'feet': foot, 'velocity': 0}.items():
            struct.pack_into('<H', data, symbols[key], value)
        for key, value in {'attack': 0, 'hurt': 0, 'invincible': 30, **setup}.items():
            data[symbols[key] ^ 1] = value
        if name == 'rooftop exit':
            for i in range(2):
                data[(symbols['enemies'] + 16 * i + 12) ^ 1] = 0
        if name.startswith('cast ') or name == 'insufficient magic':
            data[symbols['wave_life'] ^ 1] = 0
            pressed.update((4, 8))
        if name.endswith('charging'):
            results[name] = {'start_tick': word(data, 'scene_tick')}

    def after_frame(frame, video):
        nonlocal active
        if not active:
            return
        data = ram()
        name, _, _, item, _, expected = active
        values = {key: byte(data, key) for key in expected}
        done = values == expected
        taken = word(data, 'taken_items')
        if item is not None:
            done &= bool(taken & (1 << item))
        if name.startswith('break'):
            index = {'break upgrade box': 0, 'break speed box': 3,
                     'break second upgrade box': 4, 'break max-level box': 8}[name]
            done &= data[(symbols['item_ticks'] + index) ^ 1] != 0
            assert not taken & (1 << index), name
        if name == 'rooftop exit':
            done &= word(data, 'room') == 4
        if name == 'heal and combat' and done:
            effects = inspect_combat_frame(data)
            done &= effects is not None
            if done:
                values.update(effects)
                harness.write_png(args.output / 'pickup-combat.png', video)
        if name == 'heal is single use':
            done &= frame - start_frame >= 2
        if not done:
            assert frame - start_frame < 100, (name, frame, values, expected, taken)
            return
        if name.endswith('charging'):
            updates = word(data, 'scene_tick') - results[name]['start_tick']
            assert updates == (67 if name == 'normal charging' else 45), (name, updates)
            values['updates_to_fill'] = updates
        results[name] = {'frame': frame, **values}
        active = None

    harness.event_pressed = lambda _, __, button: button in pressed
    sys.argv = [sys.argv[0], '--core', str(args.core.resolve()), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--frames', '12500',
                '--script-only', '--no-audio-file']
    harness.main(before_frame=before_frame, after_frame=after_frame)
    assert 'death restarts with base upgrades' in results, results
    (args.output / 'pickups.json').write_text(json.dumps(results, indent=2) + '\n')
    print(f'PASS: {len(results)} pickup, combat, casting and retry cases')


if __name__ == '__main__':
    main()
