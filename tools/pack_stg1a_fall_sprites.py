"""Coalesce equal-colour layers on the two windows in STG1A's fall.

Run after pack_stg1a_room2_late_events.py --native and pack_md_backgrounds.py.
The assembled MD palette (not the intermediate PCE conversion) defines which
colours can share a sprite. Without the third layer the windows cost at most
144 sprite pixels per scanline. The two other actors keep their original banks.
"""
from pathlib import Path
import re

from pack_stg1a_room2_early_events import read_table, unpack_chunk
from pack_stg1a_event_objects_md import pack_trimmed_layer
from pack_stg1a_room2_late_events import emit_header, OBJECTS

ROOT = Path(__file__).resolve().parents[1] / 'game'
HEADER = ROOT / 'src/stage1a_room2_late_event_assets.h'
TILES = ROOT / 'res/gfx/stage1a_room2_late_event_tiles.bin'


def palette():
    asm = (ROOT / 'src/stage1a_state_res.s').read_text()
    block = asm.split('GLABEL res_stage1a_room2_native_pal_late\n')[1].split('.align')[0]
    words = [int(s, 16) for line in block.splitlines() if line.startswith('.word ')
             for s in line[6:].split(',')]
    if len(words) != 64:
        raise ValueError('apply the final MD background palette first')
    return words


def merge(chunks, blob, colors):
    # Slots 24, 28 and 31 have exact, opaque equivalents on palette line 0.
    # Both slots 15 and 31 are opaque black. Slot 0 would punch a hole.
    slots = {8: 14, 12: 12, 15: 15}
    if any(colors[16 + old] != colors[new] for old, new in slots.items()):
        raise ValueError('incompatible Type 22 palette')
    layers = {line: [[0] * 112 for _ in range(48)] for line in (0, 3)}
    for offset, x, y, width, height, line in chunks:
        layer = layers[0 if line == 1 else line]
        for dy, row in enumerate(unpack_chunk(blob, offset, width, height)):
            for dx, pixel in enumerate(row):
                if not pixel:
                    continue
                if layer[y + dy][x + dx]:
                    raise ValueError('overlapping colours in Type 22')
                layer[y + dy][x + dx] = slots[pixel] if line == 1 else pixel
    packed = bytearray()
    pieces = []
    for line, canvas in layers.items():
        parts, tiles = pack_trimmed_layer(canvas, len(packed) // 32, line)
        pieces.extend((p['tile_base'], p['x'], p['y'], p['width'], p['height'], line)
                      for p in parts)
        packed.extend(tiles)
    for y in range(48):
        widths = [w for _, _, top, w, h, _ in pieces if top <= y < top + h]
        if sum(widths) > 144 or len(widths) > 7:
            raise ValueError(f'Type 22 sprite budget exceeded on line {y}')
    return pieces, packed


def main():
    header = HEADER.read_text()
    data = TILES.read_bytes()
    chunks, frames, assets = (read_table(header, 'stage1a_room2_late_' + k, size)
                              for k, size in [('chunks', 6), ('frames', 9), ('assets', 5)])
    kind, frame, start, old_tiles, _ = assets[0]
    assert (kind, frame, start) == (22, 125, 0)
    assert frames[0][:6] == (22, 125, 0, 112, 48, 0)
    old_parts = frames[0][6]
    parts, blob = merge(chunks[:old_parts], data[:32 * old_tiles], palette())
    used = len(blob) // 32
    assert 0 < used <= old_tiles
    # Tick 9 uploads this bank while the playfield scrolls. Preserve the DMA
    # duration and the subsequent actors' ROM offsets and CD sector layout.
    blob.extend(bytes((old_tiles - used) * 32))
    blob.extend(data[32 * old_tiles:])
    frames[0] = (*frames[0][:6], len(parts), *frames[0][7:])
    for i in range(1, len(frames)):
        fr = frames[i]
        frames[i] = (*fr[:5], fr[5] + len(parts) - old_parts, *fr[6:])

    def limits(field):
        return {k: int(re.search(rf'TYPE{k}_VDP_{field} (\d+)', header)[1]) for k in OBJECTS}

    if blob != data or chunks[:old_parts] != parts:
        TILES.write_bytes(blob)
        emit_header(HEADER, len(blob) // 32, frames, parts + chunks[old_parts:],
                    assets, limits('CAPACITY'), limits('BASE'))
    print(f'Type 22: {len(parts)} pieces, {used}/{old_tiles} tiles')


if __name__ == '__main__':
    main()
