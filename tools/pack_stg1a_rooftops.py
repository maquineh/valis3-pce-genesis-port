"""Pack the measured rooftop BAT and actors from the native STG1A recording."""
from pathlib import Path
import json
import struct
import sys

import numpy as np

from pack_stage_state import component_pixels, pack_sprite, packed, load
from pack_stg1a_room1_walk import DESCRIPTORS, STATE
from render_pce_state import decode_sprite
from pce_gfx import bg_tile_pixels
from pce2md import pce_color_to_md

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / 'game/res/gfx'


def capture(stream, n):
    assert n % 8 == 0
    stream.seek((n - 1950) * 9732 + ((n - 1) // 8 - 1949 // 8) * 65536)
    if int.from_bytes(stream.read(4), 'little') != n:
        raise ValueError('Expected STG1A_ROOFTOPS trace')
    v = stream.read(65536)
    sat = [(x - 32, y - 64, t, a) for y, x, t, a in struct.iter_unpack('<4H', stream.read(512))]
    pal = list(map(pce_color_to_md, struct.unpack('<512H', stream.read(1024))))
    ram = stream.read(8192)
    return v, sat, pal, int.from_bytes(ram[0x9e6:0x9e8], 'little') // 16


def rgb(words):
    return (np.asarray(words, dtype=int)[..., None] >> [0, 4, 8]) & 14


def roof_pickups(vram):
    # PCE boss1/live.bin frame 4000, in PickupKind order. USA $852C
    # selects tiles 1960/1956, 1940/1936, 1948/1952, 1944 and 1924..32.
    # CRAM 3 has no ruby ramp. Use dark red and the warm highlight.
    heart = {11: 2, 12: 8, 13: 4, 15: 15}
    mana = {4: 11, 5: 12, 6: 13, 7: 7, 8: 6, 11: 14, 15: 15}
    blade = {5: 11, 6: 13, 7: 12, 8: 11, 9: 1, 10: 6,
             12: 8, 13: 5, 14: 14, 15: 15}
    badge = {4: 11, 5: 12, 6: 13, 9: 8, 11: 14, 13: 6, 14: 15, 15: 15}
    gem = {2: 1, 3: 6, 4: 11, 5: 12, 6: 13, 9: 8, 10: 4,
           11: 14, 13: 6, 14: 15, 15: 15}
    bank = bytearray()
    for pattern, ink in ((1000, heart), (970, heart), (1004, mana), (974, mana),
                         (992, blade), (994, blade), (1002, badge),
                         (966, gem), (996, gem), (998, gem)):
        pixels = decode_sprite(vram, pattern, 0, high_byte_first=True)
        bank.extend(pack_sprite([[ink[c] if c else 0 for c in row] for row in pixels]))
    return bank


def main(stream, fire_path):
    dest = rgb(np.fromfile(GFX / 'stage1a_room3_type2_pal.bin', dtype='>u2',
                           offset=2).reshape(4, 16))
    dest[:, 0] = 0

    def match(pixels, colors, lines, sprite=False):
        diff = rgb(colors)[:, None, None, :] - dest[None, lines, :, :]
        cost = (diff ** 2).sum(axis=-1)
        if sprite:
            cost[:, :, 0] = 9999
            cost[0, :, 0] = 0
        counts = np.bincount(pixels.flatten(), minlength=16)
        best = int((counts @ cost.min(axis=2)).argmin())
        return lines[best], cost[:, best].argmin(axis=1)[pixels].astype('uint8')

    # Reuse the walk descriptors, but read the post-transformation patterns.
    vram, _, player_pal, _ = capture(stream, 4000)
    cd = load(STATE)['CDRAM']
    patterns = {}
    for ptr in DESCRIPTORS:
        for i in ((1, 2, 0) if ptr == DESCRIPTORS[0] else range(cd[ptr])):
            flags, _, _, pattern = struct.unpack_from('<BbbH', cd, ptr + 1 + 5*i)
            patterns[pattern, flags] = pack_sprite(
                decode_sprite(vram, pattern, flags << 8, high_byte_first=True))
    walk = b''.join(patterns.values())
    assert len(walk) == 160 * 32
    (GFX/'stage1a_roof_walk.bin').write_bytes(walk)
    pal = (GFX/'stage1a_room3_type2_pal.bin').read_bytes()[:98]
    # Keep tile indices intact. Separate hair highlights from the night
    # sky and give the shared skin and gold ramps distinct midtones.
    colors = player_pal[336:352].copy()
    colors[1], colors[3], colors[4] = 0xe62, 0x8ce, 0x48c
    colors[9], colors[12] = 0xc0c, 0x0ae
    (GFX/'stage1a_roof_pal.bin').write_bytes(pal + struct.pack('>16H', *colors))
    # Preserve the native indices for transformed poses. The earlier action
    # atlas was quantized against the pre-transformation palette.
    dest[3] = rgb(player_pal[336:352])
    # Keep the PCE masks. Use the shared player line for every reward.
    bank = bytearray(roof_pickups(vram))
    # Native casting animation. $238e fell from 24 to 20 on frame 2820.
    # The player uses palette 5, flames use palette 7.
    with fire_path.open('rb') as fire:
        v, _, colors, _ = capture(fire,2880)
        for t in (846,876):
            pixels = np.array(decode_sprite(v,t,0,high_byte_first=True))
            _, mapped = match(pixels,colors[368:384],[3],True)
            bank.extend(pack_sprite(mapped.tolist()))
        # SAT 2980..3003, guard defeat. Composite the sparkle and ring.
        v, _, colors, _ = capture(fire,2984)
        bursts = bytearray()
        for n in (2980,2984,2988,2992,2996,3000):
            fire.seek((n-1950)*9732+(n//8-1949//8)*65536+4)
            canvas = np.zeros((36,32),dtype=int)
            for y,x,t,h in reversed(list(struct.iter_unpack('<4H',fire.read(512)))):
                if h&15 != 10 or not 51 <= x <= 67 or not 192 <= y <= 212:
                    continue
                rows = np.array(decode_sprite(v,t,h,high_byte_first=True))
                area = canvas[y-192:y-192+len(rows),x-51:x-51+rows.shape[1]]
                np.copyto(area,rows,where=rows!=0)
            assert canvas.any()
            _, mapped = match(canvas[:32],colors[416:432],[3],True)
            bursts.extend(pack_sprite(mapped.tolist()))
        # Third breath frame, SAT 2410. Patterns are resident at 2416.
        v, _, colors, _ = capture(stream,2416)
        parts = [(0,0,504,0x1081),(9,0,504,0x1081),
                 (17,16,500,0x81),(24,16,466,0x81)]
        canvas = np.array(component_pixels(v,parts,48,32))
        _, mapped = match(canvas,colors[272:288],[3],True)
        bursts.extend(pack_sprite(mapped.tolist()))
        (GFX/'stage1a_roof_bursts.bin').write_bytes(bursts)
        for n in (2824,2896,2832,2864):
            v,sat,_,_ = capture(fire,n)
            pose = np.zeros((48,32),dtype=int)
            for x,y,t,h in sat:
                if h&15 == 5 and x == 121:
                    rows = decode_sprite(v,t,h,high_byte_first=True)
                    pose[y-152:y-152+len(rows)] = rows
            assert pose.any()
            bank.extend(pack_sprite(pose.tolist()))
    assert len(bank) == 144*32
    (GFX/'stage1a_roof_spells.bin').write_bytes(bank)
    actions = bytearray()
    patterns = (872,864,776,768,962,772,784,812,780,814,808,800,688,
                664,840,836,728,696,664,688,656,744,736,712,704)
    import re
    desc = (ROOT/'game/src/stage1a_action_assets.h').read_text()
    slots = re.findall(r'{(\d+), (\d+), (\d+), [03]}', desc)
    for i, t in enumerate(patterns):
        offset, w, h = map(int, slots[i])
        assert len(actions) == offset * 32
        flags = (256 if w == 32 else 0) | (4096 if h == 32 else 0)
        if i >= 16:
            flags |= 2048
        pixels = np.array(decode_sprite(vram, t, flags, high_byte_first=True))
        if i < 2:
            _, pixels = match(pixels, player_pal[352:368], [3], True)
        elif i == 4:
            _, pixels = match(pixels, player_pal[384:400], [0], True)
        actions.extend(pack_sprite(pixels.tolist()))
    assert len(actions) == 256 * 32
    # Two hurt frames are mirrored copies of the slide windup. Reuse their
    # slots for poses, then fill the gaps before the walk and type-2 banks.
    extra = bytearray()
    pose_tiles = {}
    for t, flags in ((792,17),(824,17),(788,1),(832,1),(820,1),
                     (844,0),(816,0),(818,0),(680,0)):
        offset = len(extra)//32
        base = 1173 if offset < 32 else 812-32 if offset < 56 else 1253-56
        pose_tiles[t] = base+offset
        extra.extend(pack_sprite(decode_sprite(vram,t,flags << 8,high_byte_first=True)))
    assert len(extra) == 72*32
    # Each short descriptor can reference one half of a larger pattern.
    pose_tiles[796] = pose_tiles[792]+2
    # Fit the full crescent inside the crouching stance. Leave the
    # standing projectile unchanged and preserve both pointed ends.
    arc = np.vstack([decode_sprite(vram,864,4096,high_byte_first=True),
                     decode_sprite(vram,872,0,high_byte_first=True)])
    _, arc = match(arc,player_pal[352:368],[3],True)
    extra.extend(pack_sprite(arc[np.linspace(0,47,32).round().astype(int)].tolist()))
    assert len(extra) == 80*32
    (GFX/'stage1a_roof_poses.bin').write_bytes(extra[32*32:])
    poses = []
    for ptr in (0x86f8,0x86fe,0x8713,0x8723,0x872e,0x873e,0x8758,0x8772):
        parts = []
        for i in range(cd[ptr]):
            flags,y,x,t = struct.unpack_from('<BbbH',cd,ptr+1+i*5)
            w,h = (32 if flags&1 else 16), (32 if flags&16 else 16)
            tile = pose_tiles[t]
            if t in (792,796,824) and h == 16 and w == 32:
                parts.extend([(tile,x,y-8,16,h),(tile+8,x+16,y-8,16,h)])
            else:
                parts.append((tile,x,y-8,w,h))
        poses.append(parts)
    lines = ['/* Generated from the native crouch and air descriptors. */',
             'static const RoofPart roof_poses[8][7] = {']
    for parts in poses:
        lines.append('  {'+', '.join('{%d,%d,%d,%d,%d}' % q for q in parts)+'},')
    lines.append('};')
    (ROOT/'game/src/stage1a_roof_poses.h').write_text(chr(10).join(lines)+chr(10))
    actions[176*32:208*32] = extra[:32*32]
    (GFX/'stage1a_roof_actions.bin').write_bytes(actions)
    tiles, entries, cache = bytearray(), [], {}
    # The sky flashes. Use the dark phase as a common palette.
    _, _, colors, _ = capture(stream, 2112)
    for n in range(2080, 3896, 8):
        v, _, _, camera = capture(stream, n)
        bat = np.frombuffer(v, dtype='<u2').reshape(-1, 64)
        for col in range(len(entries) // 22, (camera + 256) // 8):
            if col * 8 < camera:
                raise ValueError('Missing BAT column')
            for word in bat[7:29, col % 64]:
                addr = int(word & 4095) * 32
                pattern = v[addr:addr+32]
                bank = int(word >> 12) * 16
                key = (pattern, bank, col >= 184)
                if key not in cache:
                    pixels = np.array(bg_tile_pixels(pattern))
                    lines = [0, 2] if col >= 184 else [0, 1, 2]
                    line, mapped = match(pixels, colors[bank:bank+16], lines)
                    cache[key] = (line << 13) | (len(tiles) // 32)
                    tiles.extend(packed(mapped.flatten().tolist()))
                entries.append(cache[key])
    assert len(entries) == 256 * 22
    header = ['/* Generated by tools/pack_stg1a_rooftops.py */']
    # Keep the original HUD patterns at tiles 491..643.
    split = None
    for name, n, slots, w, h in (
        ('SIGN', 3496, range(4, 8), 48, 96),
        ('GUARD', 2512, (12, 13), 32, 48),
        ('FIRE', 2512, range(4), 48, 32),
        ('DIVE', 2224, (2,), 32, 32),
        ('BAT', 2192, (3,), 32, 32),
        ('BOSS', 4000, range(3, 7), 48, 64),
        ('CAST', 4896, range(5, 12), 64, 80),
        ('ORB', 4896, (4,), 32, 32),
        ('FLAME', 2512, range(4, 8), 48, 32),
    ):
        v, sat, pal, _ = capture(stream, n)
        parts = [sat[i] for i in slots]
        left, top = min(q[0] for q in parts), min(q[1] for q in parts)
        canvas = np.array(component_pixels(v, [(x-left, y-top, t, a)
                          for x, y, t, a in parts], w, h))
        bank = 256 + (parts[0][3] & 15) * 16
        if name == 'ORB':
            boss_colors = pal[256:272]
            # USA room 25, GX frame 1280, SAT tiles 1225/1229.
            # Keep the PCE orb mask and use the boss's neutral ramp.
            ink = (0, 11, 10, 10, 11, 12, 6, 7, 8, 9, 10, 11, 12, 12, 14, 15)
            canvas = np.asarray(ink)[canvas]
        if name in ('BOSS', 'CAST', 'ORB'):
            line = 1
        else:
            line, canvas = match(canvas, pal[bank:bank+16], [0, 1, 2, 3], True)
        start = len(tiles) // 32
        if split is None and start + w*h//64 > 491:
            split = start
        base = start if split is None else 644 + start - split
        header.append(f'#define ROOF_{name} {base}, {w}, {h}, {line}')
        for y in range(0, h, 32):
            for x in range(0, w, 32):
                tiles.extend(pack_sprite(canvas[y:y+32, x:x+32].tolist()))
    count = len(tiles) // 32
    if split is None:
        split = count
    assert split <= 491 and count - split <= 168
    header.extend([f'#define ROOF_FIRST {split}', f'#define ROOF_SECOND {count-split}'])
    # Guards and the arena never coexist. Swap their VRAM banks on entry.
    extra = bytearray()
    for name,n,slots,w,h in (
        ('BREATH',2416,(10,11),32,48), ('GUARD_STEP',2424,(8,9),32,48),
        ('GUARD_BACK',2496,(12,13),32,48), ('BAT_STEP',2200,(4,),32,32),
        ('RISE',2216,(2,),32,32), ('BAT_LAND',2256,(1,),32,32),
        ('GUARD_IDLE',2448,(8,9),32,48),
        ('CHANNEL',4872,range(3,10),64,80), ('THROW',5024,(5,6),48,64)):
        v,sat,pal,_ = capture(stream,n)
        parts = [sat[i] for i in slots]
        left,top = min(a[0] for a in parts),min(a[1] for a in parts)
        canvas = np.array(component_pixels(v,[(x-left,y-top,t,a)
                          for x,y,t,a in parts],w,h))
        offset = len(extra)//32
        if name == 'CHANNEL':
            assert offset == 144
        if offset >= 144:
            base,line = 1280+offset-144,1
        else:
            bank = 256 + (parts[0][3]&15)*16
            line,canvas = match(canvas,pal[bank:bank+16],[0,2,3],True)
            base = 644+offset
        header.append(f'#define ROOF_{name} {base}, {w}, {h}, {line}')
        # Match the PCE head/body split so the idle head can use the stride.
        if name in ('GUARD_STEP', 'GUARD_IDLE'):
            extra.extend(pack_sprite(canvas[:16].tolist()))
            canvas = canvas[16:]
        extra.extend(pack_sprite(canvas.tolist()))
    assert len(extra) == (144+128)*32
    (GFX/'stage1a_roof_motion.bin').write_bytes(extra)
    # One complete orbit in the SAT, relative to the boss anchor.
    orbit = []
    for n in range(4872,4936):
        stream.seek((n-1950)*9732 + (n//8-1949//8)*65536 + 4)
        sat = struct.iter_unpack('<4H',stream.read(512))
        y,x = next((y,x) for y,x,t,a in sat if t==472 and y<288)
        orbit.append((x-32+16-(200-(n-4868)//4), y-64+16-192))
    header.append('static const s8 roof_orbit[64][2] = {')
    for i in range(0,64,8):
        header.append('  '+','.join('{%d,%d}' % p for p in orbit[i:i+8])+',')
    header.append('};')
    info = json.loads((ROOT / 'docs/stg1a-rooftops.json').read_text())
    spans = info['spans_x0_x1_local_y']
    heights = bytes(y or 0 for a, b, y in spans for _ in range(a, b, 8))
    assert len(heights) == 256
    (ROOT / 'game/src/stage1a_roof_assets.h').write_text('\n'.join(header)+'\n')
    (GFX/'stage1a_roof_tiles.bin').write_bytes(tiles)
    (GFX/'stage1a_roof_map.bin').write_bytes(np.array(entries, dtype='>u2').tobytes())
    (GFX/'stage1a_roof_floor.bin').write_bytes(heights)
    (GFX/'stage1a_roof_boss_pal.bin').write_bytes(struct.pack('>16H', *boss_colors))


if __name__ == '__main__':
    with Path(sys.argv[1]).open('rb') as stream:
        fire_path = Path(sys.argv[2]) if len(sys.argv)>2 else Path(sys.argv[1]).parent.parent/'fire16d/live.bin'
        main(stream, fire_path)
