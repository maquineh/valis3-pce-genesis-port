"""Compare the first armed attack with the PCE continued source state."""
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_bytes()
target = Path(sys.argv[2])
differences = []
for frame in range(1, 121):
    ram = source[frame * 8192:(frame + 1) * 8192]
    dump = (target / f"attack-parity{frame + 1081}.ram").read_bytes()
    offset = dump.find(b"1VTA")
    if len(ram) != 8192 or offset < 0:
        raise ValueError(f"Missing state for frame {frame}")
    words = [int.from_bytes(dump[i:i + 2], "little")
             for i in range(offset, offset + 66, 2)]
    actor_slot = weapon_slot = 9
    expected = ((ram[0x581] * 256 + ram[0x568]) // 16,
                (ram[0x54f] * 256 + ram[0x536]) // 16,
                ram[0x43c], ram[0x46e], ram[0x38d], ram[0x4eb],
                100*ram[0x104e] + ram[0x104d], ram[0x104f], ram[0x390])
    actual = (((words[4] << 16) | words[5]) >> 8, words[6], words[13], words[14],
              words[22], words[23], words[30], words[31], words[32])
    if expected != actual:
        differences.append((frame, expected, actual))
    source_weapon = bool(ram[0xa16 + weapon_slot])
    if source_weapon != bool(words[27]):
        differences.append((frame, source_weapon, bool(words[27])))
    if frame <= 26:
        expected_actor = (ram[0x6f9 + actor_slot], bool(ram[0x3d9 + actor_slot] & 0x40))
        actual_actor = (words[28], bool(words[29]))
        if expected_actor != actual_actor:
            differences.append((frame, expected_actor, actual_actor))
    if source_weapon:
        weapon_x = (ram[0xddf + weapon_slot] * 256 + ram[0xdac + weapon_slot]) // 16
        weapon_y = (ram[0xe45 + weapon_slot] * 256 + ram[0xe12 + weapon_slot]) // 16
        if (weapon_x, weapon_y) != tuple(words[25:27]):
            differences.append((frame, (weapon_x, weapon_y), tuple(words[25:27])))
if differences:
    raise SystemExit(f"{len(differences)} mismatches, first: {differences[:4]}")
print("120 frames match player state and weapon presence and position.")
print("26 first-attack frames match enemy health and defeat.")
