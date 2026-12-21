#!/usr/bin/env python3
"""Exercise the selectable STG2C dungeon boss through Genesis Plus GX.

The title menu keeps CITY as the default.  One LEFT selects the boss scene
(index 10 in the module list), which the test loads and then drives with the
controller. Compare the boss and a moving projectile on screen with their PCE
capture and check that beating the 16-HP boss opens STAGE3A.
"""
import argparse
import ctypes as ct
import json
import struct
import sys
from pathlib import Path

from PIL import Image

import test_megacd_libretro as harness
from extract_state import find_var, load
from pack_stage2_boss import STATE, captured_actor
from pce_gfx import vce_word_to_rgb

SCENE = 20
INTRO_TICKS = 1022
PLAYER = 0xC0C0
BOSS_X = 0xC0BE
BOSS_BOB = 0xC0BA
BOSS_HP = 0xC0B8
INTRO = 0xC09C
PLAYER_HP = 0xC0AC
BOSS_CLEAR = 0xC0B0
FIRE = 0xC000


def check_captured_art(output, samples):
    state = load(STATE)
    vram, sat = find_var(state, b'VRAM'), find_var(state, b'SAT')
    colors = struct.unpack('<512H', find_var(state, b'color_table'))
    for name, slots, width, height, opaque in (
            ('boss', (2, 3, 4, 5), 48, 64, 1319), ('fire', (6,), 16, 16, 203)):
        assert name in samples, 'no unobscured %s frame reached' % name
        frame, left, top, flip = samples[name]
        shot = Image.open(output / (name + '.png')).convert('RGB')
        pixels, line = captured_actor(vram, sat, colors, slots, width, height)
        reference = Image.new('RGB', (width, height), (255, 0, 255))
        observed = reference.copy()
        matched = total = 0
        for y, row in enumerate(pixels):
            for x, index in enumerate(reversed(row) if flip else row):
                if not index:
                    continue
                want = vce_word_to_rgb(line[index])
                got = shot.getpixel((left + x, top + y))
                reference.putpixel((x, y), want)
                observed.putpixel((x, y), got)
                total += 1
                # Genesis Plus GX expands the 3-bit channels on a different ramp.
                if max(abs(a - b) for a, b in zip(want, got)) <= 20:
                    matched += 1
        reference.save(output / (name + '-reference.png'))
        observed.save(output / (name + '-observed.png'))
        assert matched == total == opaque, (name, frame, matched, total, opaque)
        print('PASS: %s %d/%d captured pixels at frame %d' % (name, matched, total, frame))

    hud = Image.open(output / 'boss.png').convert('RGB').crop((0, 0, 256, 16))
    red = hud.getpixel((0, 0))
    assert red[0] > 200 and red[1] < 80 and red[2] == 0, ('health cell color', red)
    expected = Image.new('RGB', hud.size)
    expected.paste(red, (0, 0, 3 * 8, 8))
    expected.paste(red, (16 * 8, 0, 32 * 8, 8))
    assert hud.tobytes() == expected.tobytes(), 'incorrect health cells at full HP'
    print('PASS: three player and sixteen boss health cells visible at full HP')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, help='matching game build with symbols')
    args = parser.parse_args()
    from test_story_frames import ActPlayback
    movie=ActPlayback(args.artifacts or args.cue.parent / "game",13)
    global PLAYER, BOSS_X, BOSS_BOB, BOSS_HP, INTRO, PLAYER_HP, BOSS_CLEAR, FIRE
    artifacts = args.artifacts or args.cue.parent / 'game'
    sym = artifacts / 'build/stg2boss.mmd.elf.sym'
    if args.artifacts or sym.exists():
        addresses = {parts[2]: int(parts[0], 16) & 65535
                     for line in sym.read_text().splitlines()
                     if len(parts := line.split()) == 3 and parts[1] in ('b', 'B')}
        PLAYER, BOSS_X, BOSS_BOB, BOSS_HP, INTRO, PLAYER_HP, BOSS_CLEAR, FIRE = (
            addresses[key] for key in ('stage_player', 'boss_x', 'boss_bob', 'boss_hp',
                                       'intro_tick', 'player_hp', 'boss_clear', 'fire'))
    args.output = args.output.resolve()
    if args.output.exists():
        parser.error('output must be a fresh directory')
    args.output.mkdir(parents=True)

    core = ct.CDLL(str(args.core.resolve()))
    core.retro_get_memory_data.argtypes = [ct.c_uint]
    core.retro_get_memory_data.restype = ct.c_void_p

    cache = {'frame': -1, 'keys': set()}
    events = []
    samples = {}
    last = None
    transitions = []
    previous_scene = None

    def event(_, frame, button):
        nonlocal last, previous_scene
        if cache['frame'] == frame:
            return button in cache['keys']
        cache['frame'] = frame
        keys = set()
        if 600 <= frame < 604 or 2320 <= frame < 2324 or 2600 <= frame < 2604:
            keys.add(3)
        if 2250 <= frame < 2254 or 2450 <= frame < 2454:
            keys.add(5)  # DOWN / UP in the title menu
        if 2470 <= frame < 2474:
            keys.add(6)  # one LEFT from CITY to BOSS
        address = core.retro_get_memory_data(2)
        if address and frame >= 2600:
            raw = ct.string_at(address, 65536)
            scene = raw[0xf501]
            byte = lambda a: raw[a ^ 1]
            x, y = struct.unpack_from('<HH', raw, PLAYER)
            boss_x = struct.unpack_from('<h', raw, BOSS_X)[0]
            boss_hp = byte(BOSS_HP)
            intro = struct.unpack_from('<H', raw, INTRO)[0]
            player_hp = byte(PLAYER_HP)
            clear = byte(BOSS_CLEAR)
            snapshot = (scene, x, boss_x, boss_hp, intro, player_hp, clear)
            if snapshot != last:
                events.append({'frame': frame, 'scene': scene, 'x': x, 'y': y,
                               'boss_x': boss_x, 'boss_hp': boss_hp,
                               'intro': intro, 'player_hp': player_hp,
                               'clear': clear})
                last = snapshot
            if scene != previous_scene:
                transitions.append(scene)
                previous_scene = scene
            if scene == SCENE and intro >= INTRO_TICKS and not clear:
                distance = boss_x + 8 - x
                if distance > 38:
                    keys.add(7)
                elif distance < 20:
                    keys.add(6)
                elif frame % 20 < 2:
                    # Hold RIGHT with the attack so the facing check targets
                    # the boss even after backing away.
                    keys.add(7)
                    keys.add(8)
            # The upcoming video frame displays the sprite list prepared on
            # the preceding VBlank. Sample positions here, before retro_run
            # advances them, rather than guessing an offset in the screenshot.
            if scene == SCENE and intro == 200 and 'boss' not in samples:
                bob, feet = struct.unpack_from('<hh', raw, BOSS_BOB)
                samples['boss'] = frame, boss_x - 8, feet - bob - 64, boss_x > x
            if scene == SCENE and intro == INTRO_TICKS and boss_hp and 'fire' not in samples:
                for i in range(4):
                    addr = FIRE + 6 * i
                    fx, fy = struct.unpack_from('<hh', raw, addr)
                    if (byte(addr + 5) and 0 <= fx <= 240 and
                            abs(fx - x) >= 64 and abs(fx - boss_x) >= 64):
                        samples['fire'] = frame, fx, fy, byte(addr + 4) == 2
                        break
        cache['keys'] = keys
        return button in keys

    harness.event_pressed = event
    sys.argv = ['boss', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output),
                '--frames', '11000', '--script-only', '--no-audio-file',
                '--capture', '3000', '--capture', '4000', '--capture', '4500',
                '--capture', '5000', '--capture', '5500', '--capture', '6000',
                '--capture-ram', '3000', '--capture-ram', '4500',
                '--capture-ram', '5000', '--capture-ram', '5500',
                '--capture-ram', '6000']

    def capture_art(frame, video):
        if previous_scene is not None:
            movie.check(previous_scene,frame,video,core.retro_get_memory_data(2))
        for name, sample in samples.items():
            if frame == sample[0]:
                harness.write_png(args.output / (name + '.png'), video)

    harness.main(after_frame=capture_art)
    (args.output / 'boss-events.json').write_text(json.dumps(events, indent=2))
    print('scenes', transitions)
    movie.finish()
    fight = [e for e in events if e['scene'] == SCENE and e['intro'] == INTRO_TICKS]
    hp = [e['boss_hp'] for e in fight]
    changes = [value for i, value in enumerate(hp) if i == 0 or value != hp[i - 1]]
    assert changes == list(range(16, -1, -1)), ('boss HP during combat', changes)
    assert fight[-1]['clear'], 'boss did not enter its defeated state'
    assert (SCENE, 45, 5) in zip(transitions, transitions[1:], transitions[2:]), ('STAGE3A follows the boss', transitions)
    print('PASS: boss loaded, took sixteen hit points and opened STAGE3A')
    check_captured_art(args.output, samples)


if __name__ == '__main__':
    main()
