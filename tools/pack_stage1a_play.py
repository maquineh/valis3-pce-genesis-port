"""Build native Stage 1A player and placement graphics from TJCD0009 track 2."""
from hashlib import sha256
import json
from pathlib import Path
import struct

from pce2md import pce_color_to_md
from pce_stage_tables import pack_scene, distance
from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance as R, track2_payload
from pack_stage1a_hud import generate as generate_hud


ROOT = Path(__file__).resolve().parents[1]
NAME = "stg1a_play"
SOURCE_STATE = next((ROOT / "states").glob("*.stg1a.mc1"))


def pointer(bank, at):
    offset = struct.unpack_from("<H", bank, at)[0] - 0xA000
    if not 0 <= offset < len(bank):
        raise ValueError(f"Pointer at {at:#x} outside mapped bank")
    return offset


def pattern_tiles(pattern, mapping):
    """One 16×16 VDC pattern becomes four VDP tiles in sprite column order."""
    planes = struct.unpack("<64H", pattern)
    packed = bytearray()
    for left in (0, 8):
        for top in (0, 8):
            for y in range(top, top + 8):
                row = [mapping[sum((planes[p*16+y] >> (15-x) & 1) << p for p in range(4))]
                       for x in range(left, left + 8)]
                packed.extend(a << 4 | b for a, b in zip(row[::2], row[1::2]))
    return bytes(packed)


def room_timeline(name, start, finish_room, marker_base):
    """Encode a recorded forced-control sequence and its dialogue pauses."""
    folder = ROOT / f'build/pce_parity/input/{name}-script'
    trace = json.loads((folder / 'trace.json').read_text())
    ram = (folder / 'base-ram.bin').read_bytes()
    frames = trace['frames']
    pages = trace['dialogue_pages']
    if frames[-1]['room'] != finish_room or len(ram) != len(frames)*8192:
        raise ValueError(f'Incomplete original {name} execution')
    def values_at(f, kind):
        r = ram[f*8192:(f+1)*8192]
        def coord(high, low):
            return (r[high] * 256 + r[low]) // 16
        def actor(slot):
            flags = r[0x3f2 + slot]
            return (coord(0x582 + slot, 0x569 + slot),
                    coord(0x550 + slot, 0x537 + slot),
                    (flags << 8) | r[0x46f + slot])
        camera_x = (r[0x9e7]*256+r[0x9e6]) // 16
        camera_y = (r[0x9e9]*256+r[0x9e8]) // 16
        return (kind, coord(0x581, 0x568), coord(0x54f, 0x536), r[0x43c], r[0x46e],
                  camera_x, camera_y, r[0x26], *actor(22), *actor(23), *actor(21), r[0x38d],
                  100*r[0x104e]+r[0x104d], r[0x104f], r[0x390],
                  coord(0x889+22, 0x870+22), coord(0x857+22, 0x83e+22),
                  coord(0x889+23, 0x870+23), coord(0x857+23, 0x83e+23),
                  coord(0x889+21, 0x870+21), coord(0x857+21, 0x83e+21),
                  r[0x3d9+22], r[0x3d9+23], r[0x3d9+21])
    result = bytearray()
    count = 0
    f = start if start is not None else trace['inputs'][4] + 1
    while f < len(frames):
        if frames[f]['mode'] == 3:
            end = f
            while end < len(frames) and frames[end]['mode'] == 3:
                end += 1
            markers = [p for p in pages if f <= p['frame'] < end]
            if not markers:
                raise ValueError(f'No captured dialogue page at frame {f}')
            for page in markers:
                result.extend(struct.pack('>30H', *values_at(page['frame'], 0x8000 | (marker_base + page['page']))))
                count += 1
            f = end
            continue
        kind = 1 if name == 'room2' and frames[f]['room'] == 3 else 0
        result.extend(struct.pack('>30H', *values_at(f, kind)))
        count += 1
        f += 1
    result.extend(struct.pack('>30H', 0xffff, *([0]*29)))
    return result, count


def generate(out):
    t = track2_payload(ROOT)
    stage_base = R.STAGE_SECTORS["STG1A"] * 2048
    stage = t[stage_base:stage_base + R.STAGE_BYTES]
    state = parse_sections(decompress(SOURCE_STATE))
    room1_state = parse_sections(decompress(ROOT / 'build/pce_parity/input/hud-source/frame-0840.state.gz'))
    cdram = state["HuC"]["CDRAM"][2]
    player = t[R.PLAYER_TABLES_TRACK2:R.PLAYER_TABLES_TRACK2+8192]
    adpcm = state["APCM"]["ADPCM.RAM"][2]
    if cdram[0x8000:0xA000] != player:
        raise ValueError("Player animation bank differs from the captured bank $84")
    vce = room1_state['VCE']['color_table'][2]
    for pal in (2, 3):
        if vce[512+pal*32:512+(pal+1)*32] != stage[R.SPRITE_PALETTES+pal*32:R.SPRITE_PALETTES+(pal+1)*32]:
            raise ValueError(f'Room 1 sprite palette {pal} differs from retail VCE')
    vram = room1_state['VDC']['VRAM'][2]
    for pattern in (0x25a, 0x278, 0x260, 0x230, 0x238):
        at = (pattern >> 1)*128
        if vram[at:at+128] != stage[0xa000+at-0x6000:0xa000+at-0x6000+128]:
            raise ValueError(f'Room 1 sprite pattern {pattern:#x} differs from retail VDC')
    pit_state = ROOT / 'build/pce_parity/input/pit-probe/frame-0100.state.gz'
    if pit_state.exists():
        pit_fields = parse_sections(decompress(pit_state))
        pit_vram = pit_fields['VDC']['VRAM'][2]
        pit_vce = pit_fields['VCE']['color_table'][2]
        if pit_vce[544:576] != stage[R.SPRITE_PALETTES+32:R.SPRITE_PALETTES+64]:
            raise ValueError('Combat projectile palette differs from retail VCE')
        for pattern in (0x180, 0x1a0, 0x1b0, 0x1f2, 0x1f6, 0x1f0, 0x1d0):
            at = (pattern >> 1)*128
            if pit_vram[at:at+128] != stage[0xa000+at-0x6000:0xa000+at-0x6000+128]:
                raise ValueError(f'Combat sprite pattern {pattern:#x} differs from retail VDC')
    _, meta = pack_scene(stage, out, name=NAME, palette_limit=3)
    backdrop_lines = [struct.unpack_from("<16H", stage, R.PALETTE + i*32)
                      for i in meta["source_palette_lines"]]
    art = bytearray()
    cache = {}
    def tile_id(pattern, remap):
        tile = pattern_tiles(pattern, remap)
        if tile not in cache:
            cache[tile] = len(art) // 32
            art.extend(tile)
        return cache[tile]

    # $CE9E selects the $CF0A ADPCM read address by $2378; $CED0 installs
    # the corresponding sprite palette. Disc offsets are confirmed against
    # the ADPCM RAM in the supplied Stage 1A state before converting anything.
    engine_c = t[0x18000:0x1A000]
    char_pal = [struct.unpack_from("<16H", engine_c, 0xF0F + 96*i) for i in range(4)]
    graphics = []
    for character in range(4):
        src = engine_c[0xF0A + character] * 256
        bank = adpcm[src:src+0x4000]
        where = t.find(bank)
        if where < 0:
            raise ValueError(f"ADPCM source for character selector {character} differs from disc")
        graphics.append(where)

    # Native offsets and count-prefixed records; each output piece is a
    # 16x16 sprite with signed X/Y, size-independent flip bits and tile word.
    offsets, pieces, sequences = {}, bytearray(), bytearray()
    seq_indices = [0] * 256
    frame_indices = [0] * (4*128 + 256 + 1 + 128 + 256 + 128)
    def add_pose(key, bank, table, frame, source, palette, actor):
        at = pointer(bank, table + frame*2)
        if (key, frame) in offsets:
            return
        record = bytearray([0])
        for i in range(bank[at]):
            attr, dy, dx, name = struct.unpack_from("<BbbH", bank, at+1+i*5)
            width = 2 if attr & 1 else 1
            height = (1, 2, 4, 4)[attr >> 4 & 3]
            base = (name >> 1 & 511) & ~((width-1) | ((height-1) << 1))
            for row in range(height):
                for col in range(width):
                    addr = 128 * (base + 2*row + col)
                    if 0xA000 <= addr < 0xE000:
                        disc = source + addr - 0xA000
                    elif addr >= 0xE000:
                        disc = 0x14000 + addr - 0xE000
                    elif addr >= 0x6000:
                        # VDC pattern bytes in both the scripted room and the
                        # armed region match STG1A's bank at +0xA000.
                        disc = stage_base + 0xA000 + addr - 0x6000
                    else:
                        raise ValueError(f"Unexpected sprite pattern {addr:#x}")
                    x = dx + (width-1-col if attr & 8 else col)*16
                    y = dy + (height-1-row if attr & 128 else row)*16
                    pixels = t[disc:disc+128]
                    line, remap = palette
                    word = (line << 13 | (0x800 if attr & 8 else 0)
                            | (0x1000 if attr & 128 else 0) | tile_id(pixels, remap))
                    record += struct.pack(">bbH", x, y, word)
                    record[0] += 1
        frame_indices[key + frame] = len(pieces)
        offsets[key, frame] = len(pieces)
        pieces.extend(record)

    selected = {}
    for character, first in enumerate((0, 24, 12, 0x98)):
        bank = player if character != 3 else stage
        table = 0x4A8 if character != 3 else 0x744
        frames = set()
        for selector in range(first, first + (6 if character == 3 else 12)):
            at = pointer(bank, table + (selector & 127)*2)
            seq = bank[at:at+1+bank[at]*2]
            seq_indices[selector] = len(sequences)
            sequences.extend(seq)
            frames.update(seq[2::2])
        selected[character] = sorted(frames)
        for frame in frames:
            add_pose(128*character, bank, 0x4F6 if character != 3 else 0x7E4, frame,
                     graphics[character], (3, tuple(range(16))), False)
    # The original basic shot writes SAT patterns $360/$368, using sprite
    # palette 6. The target shares the character's palette line 5 and maps
    # each opaque weapon colour to the closest available entry.
    shot_colors = struct.unpack_from("<16H", engine_c, 0xF0F + 32)
    shot_map = [0] + [min(range(1, 16), key=lambda i: distance(color, char_pal[0][i]))
                      for color in shot_colors[1:]]
    frame_indices[768] = len(pieces)
    pieces.append(3)
    shot_changed_pixels = 0
    for dy, offset in ((0, 0x3A00), (-32, 0x3800), (-16, 0x3900)):
        source_pattern = t[graphics[0]+offset:graphics[0]+offset+128]
        planes = struct.unpack("<64H", source_pattern)
        for y in range(16):
            for x in range(16):
                color = sum((planes[p*16+y] >> (15-x) & 1) << p for p in range(4))
                if color and shot_colors[color] != char_pal[0][shot_map[color]]:
                    shot_changed_pixels += 1
        tile = tile_id(source_pattern, shot_map)
        pieces.extend(struct.pack(">bbH", 0, dy, 3 << 13 | tile))
    # $C0C9 selects sequence $25 for the first regular enemy's death.
    # $C131 uses character-bank frame IDs and stage sprite palette 10.
    effect_colors = struct.unpack_from("<16H", stage, R.SPRITE_PALETTES + 10*32)
    effect_targets = backdrop_lines + [char_pal[0]]
    effect_line = min(range(4), key=lambda line: sum(
        min(distance(color, target) for target in effect_targets[line][1:])
        for color in effect_colors[1:]))
    effect_map = [0] + [min(range(1,16), key=lambda i: distance(color, effect_targets[effect_line][i]))
                        for color in effect_colors[1:]]
    for frame in range(86, 91):
        add_pose(769, player, 0x4F6, frame, graphics[0], (effect_line, effect_map), False)
    # Actor template palettes and frames come from the retail initializer.
    from pce_stage_events import placements
    # The first renderable frame of each placed actor uses its own palette.
    actor_sequences = bytearray()
    actor_sequence_index = [0] * 256
    processed_sequences = set()
    actors = placements(stage)[0]
    leap = dict(next(p for p in actors if p["sequence"] == 36))
    leap["sequence"] = 37
    leap["animation_offset"] = pointer(stage, 0x744 + 37 * 2)
    firing = dict(next(p for p in actors if p["sequence"] == 39))
    firing["sequence"] = 40
    firing["animation_offset"] = pointer(stage, 0x744 + 40 * 2)
    for placement in [*actors, leap, firing]:
        sequence, pal = placement["sequence"], placement["palette"]
        if sequence in processed_sequences:
            continue
        processed_sequences.add(sequence)
        at = placement["animation_offset"]
        data = stage[at:at + 1 + 2 * stage[at]]
        actor_sequence_index[sequence] = len(actor_sequences)
        actor_sequences.extend(data)
        # VCE sprite palettes start at stage+0x464. Palette index zero is
        # transparent; its captured backdrop word can differ at runtime.
        colors = struct.unpack_from("<16H", stage, R.SPRITE_PALETTES + pal*32)
        line = min(range(len(backdrop_lines)), key=lambda l: sum(
            min(distance(c, v) for v in backdrop_lines[l][1:]) for c in colors[1:]))
        remap = [0]+[min(range(1,16), key=lambda j: distance(c,backdrop_lines[line][j]))
                     for c in colors[1:]]
        for frame in data[2::2]:
            add_pose(512, stage, 0x7E4, frame, graphics[0], (line, remap), True)
    # The captured room-1 script uses slots $16/$17, templates $10/$11,
    # and later changes slot $16 to sequence $1F and palette 5.
    for pal, frames in ((2, range(101, 111)), (3, range(111, 120)),
                        (0, (125,)), (5, (*range(50, 60), *range(65, 73)))):
        if pal == 5:
            # The retail character loader installs the civilian palette in
            # sprite line 5; the target already has it in palette line 3.
            line, remap = 3, tuple(range(16))
        else:
            # Stage+0x464 contains the VCE sprite palettes. Confirmed lines
            # 2 and 3 against the original room-1 frame's VCE state.
            colors = struct.unpack_from('<16H', stage, R.SPRITE_PALETTES + pal*32)
            line = min(range(len(backdrop_lines)), key=lambda l: sum(
                min(distance(c, v) for v in backdrop_lines[l][1:]) for c in colors[1:]))
            remap = [0] + [min(range(1,16), key=lambda j: distance(c,backdrop_lines[line][j]))
                           for c in colors[1:]]
        for frame in frames:
            add_pose(897, stage, 0x7E4, frame, graphics[3] if pal == 5 else graphics[0],
                     (line, remap), False)
    # $6A78-$6AA7 resolves hidden and revealed items through the character
    # frame table and the engine's frame/palette pairs at $6CAD.
    for item in range(11):
        frame = t[R.ENGINE_SECTOR*2048 + 0x2cad + 2*item]
        pal = t[R.ENGINE_SECTOR*2048 + 0x2cae + 2*item]
        colors = struct.unpack_from('<16H', stage, R.SPRITE_PALETTES + pal*32)
        line = min(range(len(backdrop_lines)), key=lambda l: sum(
            min(distance(c, v) for v in backdrop_lines[l][1:]) for c in colors[1:]))
        remap = [0] + [min(range(1,16), key=lambda j: distance(c,backdrop_lines[line][j]))
                       for c in colors[1:]]
        add_pose(1153, player, 0x4F6, frame, graphics[0], (line, remap), False)
    # The type-3 handler's projectile uses palette 1 and the SAT patterns
    # observed in pit-probe frames 93..100. All pattern bytes below come from
    # STG1A's sprite bank at +0xA000, verified against combat VDC RAM.
    shot_palette = struct.unpack_from('<16H', stage, R.SPRITE_PALETTES + 32)
    shot_line = min(range(len(backdrop_lines)), key=lambda l: sum(
        min(distance(c, v) for v in backdrop_lines[l][1:]) for c in shot_palette[1:]))
    shot_remap = [0] + [min(range(1,16), key=lambda j: distance(c,backdrop_lines[shot_line][j]))
                        for c in shot_palette[1:]]
    hostile_tiles = bytearray()
    for phase, (top, bottom_a, bottom_b, flip) in enumerate((
            (0x1f2, 0x1f0, 0x1d0, 0), (0x1f8, 0x1f4, 0x1d2, 0),
            (0x1fa, 0x1f0, 0x1d0, 0x1800))):
        def native(pattern):
            at = (pattern >> 1)*128
            return pattern_tiles(t[stage_base+0xa000+at-0x6000:stage_base+0xa000+at-0x6000+128], shot_remap)
        upper, lower = native(top), native(top+4)
        hostile_tiles.extend(upper[:64] + lower[:64] + upper[64:] + lower[64:])
        hostile_tiles.extend(native(bottom_a))
        hostile_tiles.extend(native(bottom_b))
    # The vertical scene preloads these chunks during its transition so sprite
    # updates do not consume an extra emulated frame when poses change.
    room2_patterns = set()
    for lookup in [*[897 + f for f in (*range(50, 60), *range(65, 73), 125)],
                   3*128 + 40, 3*128 + 47]:
        at = frame_indices[lookup]
        for i in range(pieces[at]):
            room2_patterns.add(struct.unpack_from('>H', pieces, at+3+4*i)[0] & 0x7ff)
    room2_patterns = sorted(room2_patterns)
    if len(room2_patterns) > 80:
        raise ValueError('Room 2 sprite cache exceeds the reusable VRAM area')
    player_patterns = set()
    for lookup in range(1, 9):
        at = frame_indices[lookup]
        for i in range(pieces[at]):
            player_patterns.add(struct.unpack_from('>H', pieces, at+3+4*i)[0] & 0x7ff)
    player_patterns = sorted(player_patterns)
    def words(values):
        return struct.pack(f">{len(values)}H", *values)
    blobs = {"patterns":art, "sequences":sequences, "sequence_index":words(seq_indices),
             "poses":pieces, "pose_index":words(frame_indices),
             "actor_sequences":actor_sequences, "actor_sequence_index":words(actor_sequence_index),
             "properties":stage[0x2100:0x2200], "responses":t[0x11F9B:0x11FAE],
             "sprite_palettes":words([pce_color_to_md(c) for line in char_pal for c in line])}
    blobs['room1_timeline'], room1_steps = room_timeline('room1', None, 2, 3)
    blobs['room2_timeline'], room2_steps = room_timeline('room2', 66, 3, 13)
    blobs['room2_cache'] = words([len(room2_patterns), *room2_patterns])
    blobs['hostile_tiles'] = hostile_tiles
    blobs['hostile_palette'] = words([shot_line])
    blobs['player_cache'] = words([len(player_patterns), *player_patterns])
    player_lookup = bytearray([255]) * (len(art)//32)
    for i, pattern in enumerate(player_patterns):
        player_lookup[pattern] = i
    blobs['player_cache_lookup'] = player_lookup
    for key, data in blobs.items():
        (out/f"{NAME}_{key}.bin").write_bytes(data)
    hud_blobs, hud_metadata = generate_hud(out, backdrop_lines, char_pal)
    effect_patterns = set()
    for frame in range(86, 91):
        start = frame_indices[769+frame]
        for i in range(pieces[start]):
            effect_patterns.add(struct.unpack_from(">H", pieces, start+3+4*i)[0] & 0x7ff)
    if len(effect_patterns) > 30 or meta["tiles"] + 268 + 4*len(effect_patterns) + hud_metadata["hud_tiles"] + 48 + 4*len(player_patterns) >= 1535:
        raise ValueError("Stage 1A HUD and sprite cache exceed reserved VRAM")
    if 4*len(room2_patterns) > 268 + 4*len(effect_patterns):
        raise ValueError('Room 2 sprite cache overlaps the HUD')
    meta.update(hud_metadata)
    meta.update(sprite_tiles=len(art)//32, native_blobs=list(blobs) + hud_blobs, pce_audio_track=38,
                room1_script_steps=room1_steps, room2_script_steps=room2_steps,
                player_frames=selected, character_graphics_track2=graphics,
                shot_remapped_opaque_pixels=shot_changed_pixels,
                player_table_sha256=sha256(player).hexdigest())
    (out / f"{NAME}.json").write_text(json.dumps(meta, indent=2)+"\n")
    print(f"{NAME}: {len(art)//32} native tiles, {len(offsets)} source poses")


if __name__ == "__main__":
    generate(ROOT / "build/sgdk_scenes")
