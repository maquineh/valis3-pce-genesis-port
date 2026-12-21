"""Rebuild STG2A's split HUD/background and actors from the supplied Mednafen states."""
import json
import struct
from collections import Counter
from pathlib import Path

import numpy as np
from pce_state import decompress, parse
from pce2md import pce_color_to_md
from pce_gfx import bg_tile_pixels
from render_pce_state import decode_sprite

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'game/res/gfx'
STEM = 'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48'
PREFIX = 'stage2_state_'


# Standing, two strides, attack, three more strides, rise and fall.
PLAYER_POSES = (0x8636, 0x8651, 0x865c, 0x86c3, 0x8646, 0x8667, 0x8672, 0x867d, 0x868d)


def load(path):
    return {key: value[2] for key, value in parse(decompress(str(path))).items()}


def packed(pixels):
    return bytes(a * 16 + b for a, b in zip(pixels[::2], pixels[1::2]))


def component_pixels(vram, parts, width, height):
    canvas = [[0] * width for _ in range(height)]
    for x, y, pattern, attr in reversed(parts):
        # In each 16-pixel VDC cell the two bytes of a plane are little-endian.
        for dy, row in enumerate(decode_sprite(vram, pattern, attr)):
            for dx in range(len(row)):
                value = row[dx ^ 8]
                if value:
                    assert 0 <= y + dy < height and 0 <= x + dx < width
                    canvas[y + dy][x + dx] = value
    return canvas


def pack_sprite(canvas):
    """Pack each 32x32 hardware piece in Mega Drive column-first tile order."""
    height, width = len(canvas), len(canvas[0])
    result = bytearray()
    for top in range(0, height, 32):
        for left in range(0, width, 32):
            for tx in range(left, min(left + 32, width), 8):
                for ty in range(top, min(top + 32, height), 8):
                    result.extend(packed([canvas[y][x] for y in range(ty, ty+8) for x in range(tx, tx+8)]))
    return result


def components(vram, parts, width, height):
    return pack_sprite(component_pixels(vram, parts, width, height))


def coast_height(x):
    """Foot contact in world pixels. 255 denotes open water."""
    if x < 192:
        return 176
    if x < 224:
        return 255
    if x < 432:
        return 144
    if x < 480:
        return 255
    if x < 656:
        return 128
    if x < 704:
        return 255
    if x < 880:
        return 160
    if x < 928:
        return 255
    return 144


# Stage 2A VRAM cells and CDRAM component lists, relative to the feet.
SCORPION = (0xae87, 0xae9c, 0xaeb1, 0xaec6, 0xaedb, 0xaef5, 0xaf0a)


def coast_enemies(first, colors):
    # Share the scorpion's warm ramp with the flyer's purple and green.
    bank = colors[256:272]
    for index, src in [(7,10),(8,11),(9,12),(10,1),(11,2),(12,3)]:
        bank[index] = colors[272+src]
    remap = np.array([0,10,11,12,6,7,6,4,2,1,7,8,9,13,14,15])
    frames = []
    c = first['CDRAM']
    for ptr in SCORPION:
        parts = []
        for j in range(c[ptr]):
            flags,y,x,pattern = struct.unpack_from('<BbbH',c,ptr+1+5*j)
            parts.append((x+24,y+64,pattern,flags<<8))
        pixels = np.array(component_pixels(first['VRAM'], parts, 72,64))
        # The final lunge has its stinger behind the body. Recenter it.
        left = 8 if ptr == SCORPION[-1] else 0
        width = 64 if ptr in SCORPION[-2:] else 48
        assert not pixels[:,:left].any() and not pixels[:,left+width:].any()
        frames.append(pixels[:,left:left+width])
    for pattern in (256,260):
        frames.append(remap[component_pixels(first['VRAM'],[(0,0,pattern*2,0x1100)],32,32)])
    for idx in (0,7):
        frames.append(np.where(frames[idx],15,0))
    return bank, b''.join(pack_sprite(f.tolist()) for f in frames)


def generate():
    first = load(ROOT / (STEM + '.mc0'))

    vram = first['VRAM']
    words = struct.unpack('<32768H', vram)
    colors = [pce_color_to_md(w) for w in struct.unpack('<512H', first['color_table'])]
    enemy_bank, enemy_art = coast_enemies(first, colors)
    palettes = [colors[:16], [], enemy_bank, colors[336:352]]
    hud = []
    for row in range(17, 22):
        for entry in words[row*64:row*64+32]:
            start = (entry & 0xfff)*32
            hud.append([colors[(entry >> 12)*16+i] if i else 0
                        for line in bg_tile_pixels(vram[start:start+32]) for i in line])

    # Reserve the two full actor banks and the landscape bank. Choose the
    # fourth bank by minimizing HUD error with one palette per hardware tile.
    freq = Counter(v for tile in hud for v in tile if v)
    values = sorted({0, *freq, *palettes[0], *palettes[2], *palettes[3]})
    vi = {v:i for i,v in enumerate(values)}
    rgb = np.array([[(v>>s)&7 for s in (1,5,9)] for v in values])
    distance = ((rgb[:, None]-rgb[None, :]) ** 2).sum(axis=2)
    hist = np.array([[tile.count(v) for v in values] for tile in hud])
    def errors(bank):
        # Index 0 shows the black backdrop. Sprite palettes have a different
        # hardware color zero, which is transparent on plane B as well.
        return distance[:,[vi[v] for v in [0,*bank[1:]]]].min(axis=1)
    fixed = np.minimum.reduce([hist @ errors(palettes[i]) for i in (0,2,3)])
    bank = [0]+[v for v,_ in freq.most_common(14)]+[0]
    def score(b):
        return np.minimum(fixed, hist @ errors(b)).sum()
    while True:
        best = score(bank)
        replacement = None
        for i in range(1,len(bank)-1):
            for v in sorted(freq.keys()-set(bank)):
                trial = bank.copy(); trial[i] = v
                cost = score(trial)
                if cost < best:
                    replacement, best = trial, cost
        if replacement is None:
            break
        bank = replacement
    palettes[1] = bank
    banks = [[0, *b[1:]] for b in palettes]
    lookup = [distance[:,[vi[v] for v in b]].argmin(axis=1) for b in banks]
    costs = np.array([hist @ errors(b) for b in banks])
    tiles = {bytes(32):0}
    def entry(indices, line):
        tile = packed(indices)
        return tiles.setdefault(tile,len(tiles)) | line<<13

    hud_map = []
    for t, tile in enumerate(hud):
        # The window covers moving scenery. Index zero would leak the
        # horizon through black text outlines and empty health slots.
        line = 1 + int(costs[1:,t].argmin())
        black = 15 if line == 1 else 14
        hud_map.append(entry([int(lookup[line][vi[v]]) or black for v in tile], line))
    # The saved BAT has only one grass lip and no support in the two
    # intervening sea windows. Use that same lip and rock pattern along
    # the continuous route. Collision and the art share the pixel profile.
    heights = bytes(coast_height(x) for x in range(1024))
    bat = np.array(words[:4096]).reshape(64, 64)
    def source_rows(start, end):
        strips = []
        for row in bat[start:end, :32]:
            assert all(word >> 12 == 0 for word in row)
            patterns = [bg_tile_pixels(vram[int(word) * 32:int(word) * 32 + 32])
                        for word in row]
            strips.append(np.concatenate(patterns, axis=1))
        return np.concatenate(strips, axis=0)

    # Plane B repeats horizontally. Keep its vertical phase continuous
    # across the two plane-A wraps, even when reversing direction.
    sea = source_rows(32, 54)
    # Move the distant island one cell higher. The VDP switches speeds
    # on an 8px boundary, so rows 64..71 must be clear while rising.
    sea[8:24] = sea[16:32].copy()
    sea[24:32] = sea[8:16, :8].repeat(32, axis=1)
    # The capture stores the horizon in VRAM patterns $100..$147.
    # It is above the visible BAT when the camera is at sea level.
    ridge = np.block([[np.array(bg_tile_pixels(vram[i*32:i*32+32]))
                       for i in range(start, start+8)]
                      for start in range(0x100, 0x150, 16)])
    # The upper-left cell is a blank pattern. Extend the sky above the peak.
    ridge = np.where((ridge == 0) | (ridge == 10), 4, ridge)
    ridge = np.vstack((np.full((3,64),4), ridge[:37]))
    water = np.vstack((np.tile(ridge, (1,4)), sea, sea[:8]))
    background = [entry(tile.tolist(), 0) for tile in
                  water.reshape(28,8,32,8).transpose(0,2,1,3).reshape(-1,64)]
    background = np.tile(np.array(background).reshape(28,32), (1,2)).ravel().tolist()
    cliff = source_rows(54, 64)
    maps = []
    for screen in range(4):
        yy, xx = np.indices((224, 256))
        depth = yy - np.frombuffer(heights, np.uint8, 256, screen * 256) + 3
        # Repeat just the vertical rock face below the grass cap.
        rock_row = np.where(depth < len(cliff), depth, 48 + (depth - 48) % 32)
        rock = cliff[rock_row.clip(min=0), xx]
        # Transparent sky along the grass. Keep cracks opaque over water.
        field = np.where((depth<0) | ((depth<4) & ((rock==15)|(rock==4))),
                         0, np.where(rock==0,10,rock))
        for start,end in ((192,224),(432,480),(656,704),(880,928)):
            wx = xx + screen*256
            # Bevel only the exposed outer edge, leaving the contact line intact.
            edge = np.minimum(abs(wx-start+1), abs(wx-end))
            field[(depth < 3) & (edge < 3-depth)] = 0
            field[(depth >= 3) & (edge == 0) & ((wx == start-1) | (wx == end))] = 10
        maps.extend([0] * (5 * 32))
        for tile in field[40:].reshape(23, 8, 32, 8).transpose(0, 2, 1, 3).reshape(-1, 64):
            maps.append(entry(tile.tolist(), 0))

    actors = bytearray()
    # Frame descriptors in this capture specify offsets relative to the feet.
    # Keep the original component positions.
    for ptr in PLAYER_POSES:
        c = first['CDRAM']
        parts = []
        for n in range(c[ptr]):
            flags,y,x,pattern = struct.unpack_from('<BbbH',c,ptr+1+n*5)
            parts.append((x+16,y+48,pattern,flags<<8))
        actors.extend(components(vram,parts,64,48))
    actors.extend(enemy_art)
    def write(name, data):
        (OUT/(PREFIX+name+'.bin')).write_bytes(data)
    def words_be(data):
        return struct.pack('>'+str(len(data))+'H',*data)
    write('tiles',b''.join(tiles))
    write('maps',words_be(maps))
    write('sea',words_be(background))
    write('floor',heights)
    write('hud',words_be(hud_map))
    write('pal',words_be(sum(palettes,[])))
    write('actors',actors)
    (OUT/'stage2_state.json').write_text(json.dumps(dict(screens=4, screen_rows=28,
        screen_cols=32, tiles=len(tiles), tiles_bytes=32*len(tiles),maps_bytes=2*len(maps),
        sea_bytes=2*len(background),
        pal_bytes=128, hud_rows=5, floor_bytes=len(heights), source=STEM+'.mc0', enemy_source=STEM+'.mc0', enemy_tiles=len(enemy_art)//32),indent=2)+'\n')
    print(len(tiles),'tiles;',len(actors),'actor bytes; HUD palette error',score(bank))


if __name__ == '__main__':
    generate()
