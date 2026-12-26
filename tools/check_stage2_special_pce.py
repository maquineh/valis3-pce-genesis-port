"""STG2A actor update and contact geometry during the two special animations."""
from probe_phase2 import capture
from probe_castle_actors import call, write_work, write_u16


def check(record, frames, contact):
    e = capture((344, 0, 1, 0))
    for i in range(24):
        write_work(e, 0x23d9+i, 0)
    e.mem[0x103c3c] = 0x60  # Suppress the sound call in the isolated handler.
    e.cpu.x, e.cpu.y = 9, record
    if record == 12:
        # Spawn the scorpion on the same ledge as the player.
        for a,v in [(0xd0,3),(0xd2,0),(0xd3,0x1c),(0xd6,0),(0xd7,0x15)]:
            write_work(e, 0x2000+a, v)
        call(e, 0x55a4)
        slot = 10
    else:
        call(e, 0x56d2)
        slot = 9
    write_u16(e, 0x2568, 0x2581, (424 if record == 12 else 968)*16)
    write_u16(e, 0x2536, 0x254f, (336 if record == 12 else 224)*16)
    poses = []
    for t in range(frames):
        write_work(e, 0x22d0, t)
        call(e, 0x584d)
        poses.append(e.read(0x246f+slot))
        assert tuple(e.read(a+slot) for a in (0x2618,0x2631,0x264a,0x2663,0x272b)) == contact
        assert all(e.read(a+slot) == e.read(b+slot) for a,b in
                   [(0x2870,0x2569),(0x2889,0x2582),(0x283e,0x2537),(0x2857,0x2550)])
        assert not any(e.read(0x2a27+i) for i in range(34))
    print(record, len(poses), sorted(set(poses)))
    return poses


if __name__ == '__main__':
    sting = check(12, 36, (240,0,14,16,4))
    assert sting == [53]*10+[55]*6+[56]*3+[57]*10+[56]*3+[55]*4
    storm = check(13, 240, (144,0,16,14,3))
    assert storm[180:] == [70,70,71,71,72,72]*10
