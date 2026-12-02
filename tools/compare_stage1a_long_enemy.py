"""Compare the original and target gameplay at the region 3 entrance."""
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
target = Path(sys.argv[2])
differences = []
for frame in range(427, 1218):
    ram = source[frame * 8192:(frame + 1) * 8192]
    dump = (target / f"long-enemy{frame + 481}.ram").read_bytes()
    offset = dump.find(b"1VTA")
    if len(ram) != 8192 or offset < 0:
        raise ValueError(f"Missing state for frame {frame}")
    words = [int.from_bytes(dump[i:i + 2], "little")
             for i in range(offset, offset + 66, 2)]
    expected = ((ram[0x581] * 256 + ram[0x568]) // 16,
                (ram[0x54f] * 256 + ram[0x536]) // 16,
                ram[0x43c], ram[0x46e], ram[0x38d], ram[0x4eb],
                100*ram[0x104e] + ram[0x104d], ram[0x104f], ram[0x390])
    actual = (((words[4] << 16) | words[5]) >> 8, words[6], words[13],
              words[14], words[22], words[23], words[30], words[31], words[32])
    if actual != expected:
        differences.append((frame, expected, actual))
    if frame < 618:
        source_actors = sum(bool(ram[0x3f2 + i] & 0x80) for i in range(10))
        if words[15] != source_actors:
            differences.append((frame, source_actors, words[15]))
    if 567 <= frame < 628:
        slot = 9
        expected_actor = ((ram[0x582 + slot] * 256 + ram[0x569 + slot]) // 16,
                          (ram[0x550 + slot] * 256 + ram[0x537 + slot]) // 16,
                          ram[0x46f + slot], ram[0x43d + slot])
        if tuple(words[18:22]) != expected_actor:
            differences.append((frame, expected_actor, tuple(words[18:22])))
if differences:
    raise SystemExit(f"{len(differences)} mismatches, first: {differences[:4]}")
print("791 player frames match position, animation, health, invulnerability, time and charge, through a fall and life reload.")
print("61 first-enemy frames match position and animation.")
