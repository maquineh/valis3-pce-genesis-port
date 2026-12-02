"""Convert the Stage 1A HUD from original-disc framebuffer captures."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import struct

from pce_stage_tables import distance

ROOT = Path(__file__).resolve().parents[1]
CAPTURES = ROOT / "build/pce_parity/input/hud-source"
# The saved timer values are documented in each corresponding trace state.
DIGITS = {
    0: (10, 1), 1: (600, 2), 2: (90, 0), 3: (10, 0), 4: (420, 2),
    5: (360, 2), 6: (300, 2), 7: (240, 2), 8: (180, 2), 9: (90, 1),
}


def image(frame):
    path = CAPTURES / f"frame-{frame:04}.ppm"
    data = path.read_bytes()
    magic, size, maximum, pixels = data.split(b"\n", 3)
    if magic != b"P6" or size != b"256 243" or maximum != b"255" or len(pixels) != 256*243*3:
        raise ValueError(f"{path}: expected the original 256x243 RGB framebuffer")
    return pixels


def color(pixels, x, y):
    at = (y*256+x)*3
    r, g, b = ((channel*7+127)//255 for channel in pixels[at:at+3])
    return g << 6 | r << 3 | b


def generate(out, background_palettes, character_palettes):
    original = image(10)
    sources = {frame: image(frame) for frame, _ in DIGITS.values()}
    dialogue_sources = [original]
    for frame in (10, 50):
        path = ROOT / f"build/pce_parity/input/civilian-dialogue/frame-{frame:04}.ppm"
        data = path.read_bytes()
        magic, size, maximum, pixels = data.split(b"\n", 3)
        if magic != b"P6" or size != b"256 243" or maximum != b"255" or len(pixels) != 256*243*3:
            raise ValueError(f"{path}: expected the original 256x243 RGB framebuffer")
        dialogue_sources.append(pixels)
    for path in [CAPTURES / 'frame-0840.ppm', *(
        ROOT / f'build/pce_parity/input/room1-slow/frame-{frame:04}.ppm'
        for frame in (50, 150, 250, 350)), *(
        ROOT / f'build/pce_parity/input/room1-script/dialogue-{page:02}.ppm'
        for page in range(5, 10)),
        ROOT / 'build/pce_parity/input/room2-script/dialogue-00.ppm']:
        magic, size, maximum, pixels = path.read_bytes().split(b'\n', 3)
        if magic != b'P6' or size != b'256 243' or maximum != b'255' or len(pixels) != 256*243*3:
            raise ValueError(f'{path}: expected the original 256x243 RGB framebuffer')
        dialogue_sources.append(pixels)
    # Indices shared by character 0 and the civilian remain stable at a
    # character change; other sprite-palette entries differ.
    palettes = [list(p) for p in background_palettes] + [list(character_palettes[0])]
    allowed = [list(range(1,16)) for _ in range(3)]
    allowed.append([i for i in range(1,16) if character_palettes[0][i] == character_palettes[3][i]])
    all_colors = {color(original, x, y) for y in range(48) for x in range(256)}
    for frame, position in DIGITS.values():
        all_colors.update(color(sources[frame], 216+8*position+x, 32+y)
                          for y in range(16) for x in range(8))
    for source in dialogue_sources:
        all_colors.update(color(source, x, y) for y in range(56,136) for x in range(16,240))
    all_colors.add((2 << 6) | 3)  # empty HP cell, observed at hit-visual frame 40
    mapping = {}
    for line in range(4):
        for c in all_colors:
            if c == 0:
                mapping[line,c] = (0, 0)
            else:
                i = min(allowed[line], key=lambda j: distance(c, palettes[line][j]))
                mapping[line,c] = (i, distance(c, palettes[line][i]))
    patterns = {bytes(32): 0}
    changed = 0

    def convert(pixels, opaque=False):
        nonlocal changed
        counts = Counter(pixels)
        # The dialogue panel has an opaque black fill, while normal HUD
        # pixels use colour zero as transparent. The terrain palettes have
        # an explicit nonzero black entry.
        choices = range(3) if opaque else range(4)
        line = min(choices, key=lambda i: sum(n*mapping[i,c][1] for c,n in counts.items()))
        black = next((i for i in allowed[line] if palettes[line][i] == 0), 0)
        indices = [black if opaque and c == 0 else mapping[line,c][0] for c in pixels]
        changed += sum(n for c,n in counts.items() if mapping[line,c][1])
        packed = bytes(a << 4 | b for a,b in zip(indices[::2], indices[1::2]))
        tile = patterns.setdefault(packed, len(patterns))
        return 0x8000 | line << 13 | tile

    # The 24 HP units occupy 3 coloured pixels followed by a dark pixel.
    # A depleted unit uses the original dark-blue fill sampled from frame 40
    # after the first hit, rather than making it fully transparent.
    maps = bytearray()
    for health in range(25):
        for row in range(6):
            for col in range(32):
                pixels = []
                for dy in range(8):
                    for dx in range(8):
                        x, y = col*8+dx, row*8+dy
                        c = color(original, x, y)
                        if 32 <= x < 128 and 19 <= y <= 25 and (x-32)//4 >= health and (x-32)%4 < 3:
                            c = (2 << 6) | 3
                        pixels.append(c)
                maps.extend(struct.pack(">H", convert(pixels, opaque=True)))
    digits = bytearray()
    for digit in range(10):
        frame, position = DIGITS[digit]
        for row in range(2):
            pixels = [color(sources[frame], 216 + 8*position + x, 32+8*row+y)
                      for y in range(8) for x in range(8)]
            digits.extend(struct.pack(">H", convert(pixels, opaque=True)))
    charge_maps = bytearray()
    dark_red, bright_red = color(original, 40, 41), color(original, 40, 43)
    for charge in range(44):
        for col in range(5, 16):
            pixels = []
            for dy in range(8):
                for dx in range(8):
                    x, y = col*8+dx, 40+dy
                    c = color(original, x, y)
                    if 40 <= x < 126 and 41 <= y <= 45:
                        c = (bright_red if y == 43 else dark_red) if x < 40+2*charge else 0
                    if charge == 43 and x == 126 and 42 <= y <= 44:
                        c = dark_red
                    pixels.append(c)
            charge_maps.extend(struct.pack(">H", convert(pixels, opaque=True)))
    dialogue = bytearray()
    for source in dialogue_sources:
        for row in range(10):
            for col in range(2, 30):
                pixels = [color(source, col*8+x, 56+row*8+y)
                          for y in range(8) for x in range(8)]
                dialogue.extend(struct.pack(">H", convert(pixels, opaque=True)))
    if len(patterns) > 1024:
        raise ValueError("HUD art exceeds the addressable tile range")
    blobs = {"hud_tiles": b"".join(patterns), "hud_maps": maps,
             "hud_digits": digits, "hud_charge": charge_maps, "opening_dialogue": dialogue}
    for name, data in blobs.items():
        (out / f"stg1a_play_{name}.bin").write_bytes(data)
    return list(blobs), {
        "hud_tiles": len(patterns),
        "hud_remapped_samples": changed,
        "hud_reference_ppm_sha256": {
            str(frame): sha256((CAPTURES / f"frame-{frame:04}.ppm").read_bytes()).hexdigest()
            for frame in sorted(sources)
        },
        "hud_reference_trace": "build/pce_parity/input/hud-source/trace.json",
        "civilian_dialogue_ppm_sha256": {
            str(frame): sha256((ROOT / f"build/pce_parity/input/civilian-dialogue/frame-{frame:04}.ppm").read_bytes()).hexdigest()
            for frame in (10, 50)
        },
        "room1_dialogue_ppm_sha256": {
            str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
            for path in [CAPTURES / 'frame-0840.ppm', *(
                ROOT / f'build/pce_parity/input/room1-slow/frame-{frame:04}.ppm'
                for frame in (50, 150, 250, 350)), *(
                ROOT / f'build/pce_parity/input/room1-script/dialogue-{page:02}.ppm'
                for page in range(5, 10)),
                ROOT / 'build/pce_parity/input/room2-script/dialogue-00.ppm']
        },
        "empty_hp_sample": "PCE hit-visual frame 40, x=120, y=21",
    }
