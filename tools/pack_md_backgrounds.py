"""Adapt USA cart gameplay backgrounds, leaving the source PCE packs intact."""
from pathlib import Path
from hashlib import sha256
import argparse
import csv
import struct
import re

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / 'game/res/gfx'
# Cart room indices, not offsets into compressed graphics.
ROOMS = {
    'stage1a_room0_pal': 0, 'stage1a_room1_pal': 1,
    'stage1a_room2_pal': 2, 'stage1a_room2_script_intro_pal': 2,
    'stage1a_room2_native_pal_late': 2, 'stage1a_room3_pal': 25,
    'stage1a_room3_type2_pal': 25, 'stage1a_lit_pal': 25,
    'forest': 5, 'lake': 6, 'keep0': 7, 'keep1': 8, 'keep2': 11,
    'castle0': 13, 'castle1': 14, 'castle2': 14, 'road': 15,
    'phase4c0': 17, 'phase4c1': 18, 'phase4c2': 19,
    'tower': 21, 'gallery1': 22, 'tower2': 23, 'gallery3': 24,
}


def rooms(rom):
    assert sha256(rom).hexdigest() == '6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a'
    # $17D2 selects descriptor. $184C stacks its palette pointer.
    # $188A copies common $31DE first, $189A copies 48 words to $FFD720.
    for i, descriptor in enumerate(struct.unpack_from('>30I', rom, 0x1928)):
        offset, = struct.unpack_from('>I', rom, descriptor + 46)
        colors = struct.unpack_from('>48H', rom, offset)
        assert not any(c & 0xf111 for c in colors)
        yield i, descriptor, offset, colors


def distance(a, b):
    r, g, blue = [((a >> shift) & 14) - ((b >> shift) & 14) for shift in (0,4,8)]
    return 3*r*r + 5*g*g + 2*blue*blue + (3*r+5*g+2*blue)**2 // 10


def light(c):
    return 3*(c & 14) + 6*((c >> 4) & 14) + (c >> 8)


def separate(mapping, candidates):
    """Reduce collisions while preserving the ordering of light and dark shades."""
    if len(set(mapping.values())) == len(mapping):
        return
    # Score each distinct source shade once. Repeated tile indices keep
    # their shared color. Cap drift so a crowded ramp cannot change hue
    # just to gain one more distinct color.
    initial = mapping.copy()
    for _ in range(4):
        changed = False
        for c in sorted(mapping, key=light):
            if c in (0, 0xeee):
                continue
            def score(v):
                error = distance(c, v)
                for other, mapped in mapping.items():
                    if other == c:
                        continue
                    delta = light(c) - light(other)
                    actual = light(v) - light(mapped)
                    if v == mapped:
                        error += 260
                    if delta * actual <= 0:
                        error += min(144, delta*delta // 2)
                return error
            limit = distance(c, initial[c]) + 160
            choices = [v for v in candidates if distance(c, v) <= limit]
            best = min(choices, key=score)
            if score(best) < score(mapping[c]):
                mapping[c] = best
                changed = True
        if not changed:
            break


# Source CRAM word -> (replacement, cart palette base). The extra shades
# come from the same act or the shared line at $31DE. Only the background
# slots change. In particular, opaque black still uses a nonzero index.
CITY_PINK = {0xa8e: (0xace, 0x31de)}
CITY_LIGHT = {**CITY_PINK, 0xccc: (0xccc, 0x1bb0)}
ROOF = {**CITY_LIGHT, 0xec4: (0xcc6, 0x31de)}
SHADES = {
    ('stage1a_room0_pal', 1): CITY_LIGHT,
    ('stage1a_room2_pal', 0): CITY_PINK,
    ('stage1a_room2_script_intro_pal', 0): CITY_PINK,
    ('stage1a_room2_native_pal_late', 0): {**CITY_PINK, 0x8ac: (0x88a, 0x1bb0)},
    ('stage1a_room2_native_pal_late', 1): {0xcaa: (0xeaa, 0x1bb0), 0xec4: (0xcc6, 0x31de)},
    ('stage1a_lit_pal', 1): ROOF,
    ('stage1a_room3_pal', 1): ROOF,
    ('stage1a_room3_type2_pal', 1): ROOF,
    ('forest', 1): {0xcaa: (0xaaa, 0x1de0)},
    # Leave the lower greens intact. Shifting them together produces
    # identical neighbors across the two forest layers on the wall.
    ('keep2', 0): {0x0a0: (0x0c4, 0x226e)},
    ('keep2', 1): {0x400: (0x400, 0x220e), 0x004: (0x004, 0x226e)},
    ('road', 1): {0xe84: (0xe86, 0x256c), 0xeec: (0xeec, 0x256c),
                  0xeca: (0xec8, 0x256c)},
    ('gallery3', 0): {0xaee: (0xace, 0x31de)},
}


def verify_shades(rom):
    for shades in SHADES.values():
        for word, address in shades.values():
            size = 16 if address == 0x31de else 48
            bank = struct.unpack_from(f'>{size}H', rom, address)
            assert any(i % 16 and v == word for i, v in enumerate(bank)), (word, address)


def adapt(name, colors, report=None, *, baseline=False):
    data = (GFX / (name+'.bin')).read_bytes()
    start = 2 if data[:2] == bytes.fromhex('003f') else 8
    assert data[start-2:start] == bytes.fromhex('003f')
    words = list(struct.unpack_from('>64H', data, start))
    before = words.copy()
    # Cart lines 2 and 3 supply the scenery. Preserve the two sprite
    # lines, backdrop, transparent slots and black/white HUD endpoints.
    candidates = sorted({colors[i] for i in range(16,48) if i%16})
    for base in (0,16):
        used = set()
        mapping = {0:0,0xeee:0xeee}
        for j in range(base+1,base+16):
            c = words[j]
            if c not in mapping:
                mapping[c] = min(candidates, key=lambda v: distance(c,v)+32*(v in used))
            used.add(mapping[c])
        active = {c: mapping[c] for c in before[base+1:base+16]}
        distinct = len(set(active.values()))
        separate(active, candidates)
        if len(set(active.values())) > distinct:
            mapping.update(active)
        prior = len({mapping[c] for c in active})
        fixes = {} if baseline else SHADES.get((name, base//16), {})
        for c, (word, _) in fixes.items():
            assert c in active and c not in (0, 0xeee)
            mapping[c] = word
        for j in range(base+1,base+16):
            words[j] = mapping[before[j]]
        assert len(set(words[base+1:base+16])) == (prior if baseline else len(active)), (name, base)
        if report is not None:
            final = len(set(words[base+1:base+16]))
            report.append((name, base//16, len(active), distinct, prior, final,
                           len(active)-distinct, len(active)-prior, len(active)-final))
    if name=='phase4c2' and not baseline:
        # MD room 29, $52 (tiles 1201/1209/1217). Check both full
        # tile maps before assigning three unused line-0 highlights.
        width = int.from_bytes(data[:2], 'big')
        count = 28 * (width//8 + width//16 + 16)
        cells = struct.unpack_from(f'>{count}H', data, 136+640*32)
        for t in {a & 2047 for a in cells if not (a & 0x6000)}:
            assert t < 640 and not (set(data[136+t*32:168+t*32].hex()) & set('abc'))
        assert words[10:13]==[0,0,0]
        words[10:13]=[0xeca,0xea8,0xc86]
    assert words[::16] == before[::16] and words[32:] == before[32:]
    assert len(set(words[j] for j in range(64) if j%16 or j==0)) <= 61
    return start, words[:32]


# Shared hero highlights and skin from $31DE. Leave outlines, weapon
# effects and alternate intro layouts alone. Match by source word only
# inside the known hero banks (keep uses the red-haired variant).
HERO = {0xc40:0xe60, 0x8ae:0xace, 0x46c:0x68e, 0x248:0x46a,
        0xaa4:0xcc6, 0x440:0x460, 0x088:0x0aa, 0x0cc:0x0ee,
        0x044:0x048, 0x8ce:0xace, 0x48c:0x68e}
FOES = {
    'forest': {0x00c:0x02a, 0x644:0x604, 0xa84:0xc86, 0xa62:0xa42, 0x268:0x28c},
    'lake': {0x46c:0x44c, 0x06a:0x28c, 0x4a6:0x482, 0x888:0x866, 0xccc:0xecc},
    'keep0': {0x02c:0x22c, 0x4a4:0x484, 0x262:0x242},
    'castle0': {0x044:0x046},
    'phase4c0': {0x402:0x202, 0x844:0x820},
}
FOES['keep1'] = FOES['keep0']


# T255. Line 1 pairs passed to $8CDC during combat, not room entry.
BOSS_BANKS = {'roof': (0xb510,0xb530), 'ashura': (0x6716,0x11168),
              'glames': (0x14fde,0x14ffe)}


def boss_header(rom):
    lines = ['/* Generated by tools/pack_md_backgrounds.py. USA combat CRAM. */']
    for actor, offsets in BOSS_BANKS.items():
        for bank, at in zip(('normal','damage'),offsets):
            words = struct.unpack_from('>16H',rom,at)
            assert not any(c & 0xf111 for c in words)
            if actor=='roof' and bank=='normal':
                assert (GFX/'stage1a_roof_boss_pal.bin').read_bytes()[2:] == rom[at+2:at+32]
            if bank=='damage' or actor=='ashura':
                lines.append(f'static const u16 {actor}_{bank}[16] = {{ /* ${at:X} */')
                lines.append('  '+','.join(f'0x{v:03x}' for v in words)+'};')
    return '\n'.join(lines)+'\n'


def actor_words(name, rom, table, *, entry=False):
    data = (GFX/(name+'.bin')).read_bytes()
    extra = name in ('glames','lake_cham','keep_valna')
    start = 0 if extra else (66 if data[:2] == b'\x00?' else 72)
    original = list(struct.unpack_from('>16H' if extra else '>32H', data, start))
    result = original.copy()
    common = struct.unpack_from('>16H', rom, 0x31de)
    assert set(HERO.values()) <= set(common[1:])
    if name == 'glames':
        result[1:] = (table[24][3][1:16] if entry else
                      struct.unpack_from('>15H',rom,BOSS_BANKS[name][0]+2))
    else:
        if name in FOES:
            mapping = FOES[name]
            assert set(mapping.values()) <= set(table[ROOMS[name]][3][1:16])
            result[1:16] = [mapping.get(c,c) for c in original[1:16]]
        if name not in ('stage1a_room2_script_intro_pal','stage1a_room2_native_pal_late'):
            # Keep the roof's middle gold distinct from the scenery at frame 8399.
            roof = name.startswith('stage1a_room3') or name == 'stage1a_lit_pal'
            result[-15:] = [c if roof and c == 0x088 else HERO.get(c,c)
                            for c in original[-15:]]
    assert result[::16] == original[::16]
    for i in range(1,len(result),16):
        assert len(set(result[i:i+15])) == len(set(original[i:i+15])), name
    return start, result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('cart',type=Path)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--contrast', type=Path, help='Distinct source and mapped shades per background line')
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    rom = args.cart.read_bytes()
    table = list(rooms(rom))
    verify_shades(rom)
    header = ROOT/'game/src/md_boss_colors.h'
    if not header.exists() or header.read_text()!=boss_header(rom):
        if args.check:
            raise ValueError(f'stale boss colors in {header}')
        header.write_text(boss_header(rom))
    with args.report.open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow(['room','descriptor','palette','port'])
        for i,d,p,_ in table:
            out.writerow([i,hex(d),hex(p),' '.join(n for n,k in ROOMS.items() if k==i)])
    contrast = []
    seen = set()
    def replace(m):
        name = m[1]
        if name in ('glames','lake_cham','keep_valna'):
            start, words = actor_words(name,rom,table)
            inc = f'.incbin "../res/gfx/{name}.bin"'
            return '\n'.join([f'/* MD actor {name} @ generated */',
                '.word '+','.join(f'0x{c:03x}' for c in words),
                f'{inc},32','/* end MD actor */'])
        if name not in ROOMS:
            return m[0]
        seen.add(name)
        _,_,offset,colors = table[ROOMS[name]]
        start, words = adapt(name,colors,contrast)
        inc = f'.incbin "../res/gfx/{name}.bin"'
        lines = [f'/* MD background {name} @ 0x{offset:x}, generated by pack_md_backgrounds.py */',
                 f'{inc},0,{start}']
        words += actor_words(name,rom,table)[1]
        for j in range(0,64,8):
            lines.append('.word '+','.join(f'0x{c:03x}' for c in words[j:j+8]))
        return '\n'.join(lines+[f'{inc},{start+128}','/* end MD background */'])
    for p in (ROOT/'game/src').glob('*.s'):
        old = p.read_text(encoding='utf8',errors='surrogateescape')
        new = re.sub(r'(?ms)^/\* MD background (\w+) @ .*?^/\* end MD background \*/',replace,old)
        new = re.sub(r'(?ms)^/\* MD actor (\w+) @ .*?^/\* end MD actor \*/',replace,new)
        new = re.sub(r'(?m)^\.incbin "\.\./res/gfx/(\w+)\.bin"$',replace,new)
        if new != old:
            if args.check:
                raise ValueError(f'stale palette in {p}')
            p.write_text(new,encoding='utf8',errors='surrogateescape')
    assert seen == ROOMS.keys(), ROOMS.keys()-seen
    if args.contrast:
        with args.contrast.open('w', newline='') as f:
            out = csv.writer(f)
            out.writerow('asset line source T251 T252 T253 merged251 merged252 merged253'.split())
            out.writerows(sorted(contrast))


if __name__ == '__main__':
    main()
