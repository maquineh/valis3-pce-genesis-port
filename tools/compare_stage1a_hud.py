"""Compare the visible HUD pixel mask and quantized RGB from two PPM frames."""
from pathlib import Path
import sys


def read(path):
    magic, dimensions, maximum, pixels = Path(path).read_bytes().split(b"\n", 3)
    width, height = map(int, dimensions.split())
    if magic != b"P6" or width != 256 or height < 48 or maximum != b"255":
        raise ValueError(f"{path}: expected a 256-pixel RGB PPM framebuffer")
    return pixels


source, target = map(read, sys.argv[1:3])
visible = changed = mask_errors = 0
for index in range(256 * 48):
    original = source[3*index:3*index+3]
    converted = target[3*index:3*index+3]
    mask_errors += bool(any(original)) != bool(any(converted))
    if any(original):
        visible += 1
        changed += tuple((v*7+127)//255 for v in original) != tuple((v*7+127)//255 for v in converted)
if mask_errors:
    raise SystemExit(f"HUD masks differ at {mask_errors} pixels")
print(f"HUD mask matches at 12,288 pixels; {changed}/{visible} opaque pixels differ in quantized RGB.")
