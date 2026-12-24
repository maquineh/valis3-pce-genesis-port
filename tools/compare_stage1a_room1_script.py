"""Compare the same original-disc and full-CD room-1 input sequence."""
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
target = Path(sys.argv[2])
differences = []
for frame in range(1281):
    ram = source[frame*8192:(frame+1)*8192]
    dump = (target / f'room-script{frame+1722}.ram').read_bytes()
    offset = dump.find(b'1VTA')
    if len(ram) != 8192 or offset < 0:
        raise ValueError(f'Missing state for frame {frame}')
    words = [int.from_bytes(dump[i:i+2], 'little')
             for i in range(offset, offset+82, 2)]
    def coordinate(high, low):
        return (ram[high]*256 + ram[low]) // 16
    expected = (coordinate(0x581, 0x568), coordinate(0x54f, 0x536),
                ram[0x43c], ram[0x46e], ram[0x38d], ram[0x4eb],
                100*ram[0x104e]+ram[0x104d], ram[0x104f], ram[0x390])
    actual = (((words[4] << 16) | words[5]) >> 8, words[6], words[13], words[14],
              words[22], words[23], words[30], words[31], words[32])
    if expected != actual:
        differences.append((frame, 'player', expected, actual))
    for slot, index in ((22, 33), (23, 37)):
        expected_actor = (coordinate(0x582+slot, 0x569+slot),
                          coordinate(0x550+slot, 0x537+slot),
                          ram[0x46f+slot], ram[0x3f2+slot])
        if tuple(words[index:index+4]) != expected_actor:
            differences.append((frame, f'slot {slot}', expected_actor, tuple(words[index:index+4])))
if differences:
    raise SystemExit(f'{len(differences)} mismatches, first: {differences[:5]}')
print('1,281 room-1 frames match player state and both scripted actor states.')
