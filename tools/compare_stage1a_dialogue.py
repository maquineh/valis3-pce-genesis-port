"""Compare the original opening dialogue panel's visible-pixel mask."""
from pathlib import Path
import sys


def read(path):
    magic, dimensions, maximum, pixels = Path(path).read_bytes().split(b"\n", 3)
    width, height = map(int, dimensions.split())
    if magic != b"P6" or width != 256 or height < 136 or maximum != b"255":
        raise ValueError(f"{path}: expected a 256-pixel RGB PPM framebuffer")
    return pixels


source, target = map(read, sys.argv[1:3])
differences = changed = visible = 0
for y in range(56, 136):
    for x in range(16, 240):
        index = y * 256 + x
        a, b = source[3*index:3*index+3], target[3*index:3*index+3]
        differences += bool(any(a)) != bool(any(b))
        if any(a):
            visible += 1
            changed += tuple((v*7+127)//255 for v in a) != tuple((v*7+127)//255 for v in b)
if differences:
    raise SystemExit(f"Dialogue masks differ at {differences} pixels")
print(f"Dialogue mask matches at 17,920 pixels; {changed}/{visible} opaque pixels differ in quantized RGB.")
