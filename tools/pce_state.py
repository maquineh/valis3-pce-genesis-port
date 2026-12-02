"""Read named fields from Mednafen MDFNSVST section and record boundaries."""
import gzip
import struct
from pathlib import Path


def decompress(path):
    raw = Path(path).read_bytes()
    return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw


def parse_sections(buf):
    if len(buf) < 32 or buf[:8] != b"MDFNSVST":
        raise ValueError("Expected a Mednafen MDFNSVST state")
    width, height = struct.unpack_from("<II", buf, 24)
    pos = 32 + width * height * 3
    if pos > len(buf):
        raise ValueError("Truncated state preview")
    sections = {}
    while pos < len(buf):
        if pos + 36 > len(buf):
            raise ValueError("Truncated section header")
        section = buf[pos:pos + 32].rstrip(b"\0").decode("ascii")
        length = struct.unpack_from("<I", buf, pos + 32)[0]
        pos += 36
        end = pos + length
        if end > len(buf):
            raise ValueError(f"Truncated {section} section")
        fields = {}
        while pos < end:
            n = buf[pos]
            pos += 1
            if not n or pos + n + 4 > end:
                raise ValueError(f"Invalid {section} field header")
            key = buf[pos:pos + n].decode("ascii")
            size = struct.unpack_from("<I", buf, pos + n)[0]
            pos += n + 4
            if pos + size > end:
                raise ValueError(f"Truncated {section}.{key}")
            fields[key] = (pos, size, buf[pos:pos + size])
            pos += size
        sections[section] = fields
    return sections


def parse(buf):
    """Keep the historical unqualified first-field lookup for older tools."""
    fields = {}
    for section in parse_sections(buf).values():
        for key, value in section.items():
            fields.setdefault(key, value)
    return fields


def u16(b):
    return b[0] | (b[1] << 8)


def u32(b):
    return b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24)


if __name__ == '__main__':
    import sys
    buf = decompress(sys.argv[1])
    vars = parse(buf)
    print('parsed variables:', len(vars))
    for k in ('PC', 'A', 'X', 'Y', 'S', 'SP', 'P', 'MPR', 'BaseRAM',
              'VRAM', 'color_table', 'BG_XOffset', 'BG_YOffset'):
        if k in vars:
            off, ln, data = vars[k]
            if ln <= 8:
                print('%-16s off=%06X len=%d value=%s' % (k, off, ln, data.hex(' ')))
            else:
                print('%-16s off=%06X len=%d head=%s' % (k, off, ln, data[:16].hex(' ')))
