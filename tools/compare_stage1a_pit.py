"""Compare the first pit, shooter, projectiles and contact with retail PCE."""
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
target = Path(sys.argv[2])
differences = []
for frame in range(501):
    ram = source[frame*8192:(frame+1)*8192]
    dump = (target / f'pit-target{4553+frame}.ram').read_bytes()
    offset = dump.find(b'1VTA')
    if len(ram) != 8192 or offset < 0:
        raise ValueError(f'Missing state for frame {frame}')
    words = [int.from_bytes(dump[i:i+2], 'little') for i in range(offset, offset+88, 2)]
    def coord(high, low):
        return (ram[high]*256 + ram[low]) // 16
    expected = (coord(0x581,0x568), coord(0x54f,0x536), ram[0x43c], ram[0x46e],
                ram[0x38d], ram[0x4eb], 100*ram[0x104e]+ram[0x104d], ram[0x104f], ram[0x390])
    actual = (((words[4] << 16) | words[5]) >> 8, words[6], words[13], words[14],
              words[22], words[23], words[30], words[31], words[32])
    if expected != actual:
        differences.append((frame, 'player', expected, actual))
    slots = [i for i in range(26, 16, -1) if ram[0xa16+i]]
    if len(slots) != words[41]:
        differences.append((frame, 'projectile count', len(slots), words[41]))
    elif slots:
        i = slots[0]
        shot = (coord(0xddf+i,0xdac+i), coord(0xe45+i,0xe12+i))
        if shot != tuple(words[42:44]):
            differences.append((frame, 'projectile position', shot, tuple(words[42:44])))
    if frame >= 220 and ram[0x3d9+8] & 0x80:
        actor = (coord(0x582+8,0x569+8), coord(0x550+8,0x537+8),
                 ram[0x46f+8], ram[0x43d+8], ram[0x6f9+8])
        actual_actor = (*words[18:22], words[28])
        if actor != actual_actor:
            differences.append((frame, 'shooter', actor, actual_actor))
if differences:
    raise SystemExit(f'{len(differences)} mismatches, first: {differences[:5]}')
print('501 player and projectile frames match; 281 shooter position, animation and health frames match.')
