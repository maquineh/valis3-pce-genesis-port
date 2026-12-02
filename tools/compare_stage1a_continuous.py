"""Compare a full-disc replay through the scripted rooms and combat."""
from pathlib import Path
import sys

root, target = map(Path, sys.argv[1:3])
cases = (('room1-script', 1722, 1281), ('room2-script', 3002, 1252),
         ('continuous-combat', 4253, 801))
differences = []
for name, offset, count in cases:
    source = (root / name / 'base-ram.bin').read_bytes()
    for frame in range(count):
        ram = source[frame*8192:(frame+1)*8192]
        dump = (target / f'continuous{offset+frame}.ram').read_bytes()
        start = dump.find(b'1VTA')
        if len(ram) != 8192 or start < 0:
            raise ValueError(f'Missing {name} frame {frame}')
        words = [int.from_bytes(dump[i:i+2], 'little')
                 for i in range(start, start+94, 2)]
        def coordinate(high, low):
            return (ram[high]*256 + ram[low]) // 16
        expected = (coordinate(0x581, 0x568), coordinate(0x54f, 0x536),
                    ram[0x43c], ram[0x46e], ram[0x38d], ram[0x4eb],
                    100*ram[0x104e]+ram[0x104d], ram[0x104f], ram[0x390])
        actual = (((words[4] << 16) | words[5]) >> 8, words[6], words[13], words[14],
                  words[22], words[23], words[30], words[31], words[32])
        if expected != actual:
            differences.append((name, frame, 'player', expected, actual))
        if name == 'continuous-combat':
            prop_value = ram[0xee3+4]
            prop = (ram[0x38e], prop_value,
                    ram[0xf07+4]+60 if prop_value else 0xffff)
            if prop != tuple(words[44:47]):
                differences.append((name, frame, 'magic and first prop', prop, tuple(words[44:47])))
            source_actors = sum(bool(ram[0x3d9+i] & 0x80) for i in range(10))
            if source_actors != words[15]:
                differences.append((name, frame, 'actor count', source_actors, words[15]))
            source_weapon = bool(ram[0xa16+9])
            if source_weapon != bool(words[27]):
                differences.append((name, frame, 'weapon presence', source_weapon, bool(words[27])))
            elif source_weapon:
                weapon = (coordinate(0xddf+9, 0xdac+9), coordinate(0xe45+9, 0xe12+9))
                if weapon != tuple(words[25:27]):
                    differences.append((name, frame, 'weapon position', weapon, tuple(words[25:27])))
            if 157 <= frame < 520:
                actor = (coordinate(0x582+9, 0x569+9), coordinate(0x550+9, 0x537+9),
                         ram[0x46f+9], ram[0x43d+9])
                if actor != tuple(words[18:22]):
                    differences.append((name, frame, 'first enemy', actor, tuple(words[18:22])))
        if name == 'room2-script' and 66 <= frame < 1250:
            for slot, index in ((22, 33), (23, 37)):
                actor = (coordinate(0x582+slot, 0x569+slot),
                         coordinate(0x550+slot, 0x537+slot),
                         ram[0x46f+slot], ram[0x3f2+slot])
                if actor != tuple(words[index:index+4]):
                    differences.append((name, frame, f'slot {slot}', actor, tuple(words[index:index+4])))
if differences:
    raise SystemExit(f'{len(differences)} mismatches, first: {differences[:5]}')
print('3,334 frames match player state; combat actor occupancy, first enemy, weapon, magic and first prop match.')
