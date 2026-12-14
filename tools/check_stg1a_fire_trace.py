"""Verify the STG1A fire steering model against boss17/live.bin."""
from pathlib import Path
import sys


def read_ram(stream, n):
    stream.seek((n-1950)*9732 + (n//8-1949//8)*65536 + 1540)
    data = stream.read(8192)
    assert len(data) == 8192, n
    return data


def predict(old, new, j):
    x = old[0xdb7+j] + 256*old[0xdea+j]
    y = old[0xe1d+j] + 256*old[0xe50+j]
    # Movement precedes steering, damage follows all four steering decisions.
    tx = new[0x880] + 256*new[0x899]
    ty = new[0x84e] + 256*new[0x867] - 256
    if old[0x4fc] > 1 or abs((tx-x)>>8) + abs((ty-y)>>8) >= 9:
        tx = new[0x568] + 256*new[0x581]
        ty = new[0x536] + 256*new[0x54f] - 1024
    dx, dy = tx-x, ty-y
    sector = sum(abs(dy)*16 >= abs(dx)*t for t in (3,10,23,80))
    desired = (12 if dx<0 else 4) + (sector if (dx<0)==(dy<0) else -sector)
    angle = old[0xceb+j]
    delta = (desired-angle)&15
    return (angle + (1 if 0<delta<8 else -1 if delta else 0))&15


if __name__ == '__main__':
    count = 0
    with Path(sys.argv[1]).open('rb') as stream:
        old = read_ram(stream,5074)
        for n in range(5075,5494):
            new = read_ram(stream,n)
            for j in range(4):
                if old[0xa21+j] and new[0xa21+j] and old[0xb20+j]<new[0xb20+j]:
                    assert predict(old,new,j) == new[0xceb+j]&15, (n,j)
                    count += 1
            old = new
    assert count == 878, count
    print('PASS: 878 native steering decisions')
