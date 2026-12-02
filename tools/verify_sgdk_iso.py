"""Read ISO9660 directory records and compare every linked Sega CD program."""
from pathlib import Path
import struct
import sys


def directory(iso, sector, length):
    offset = 0
    base = sector * 2048
    result = {}
    while offset < length:
        at = base + offset
        size = iso[at]
        if not size:
            offset = (offset // 2048 + 1) * 2048
            continue
        record = iso[at:at + size]
        name = record[33:33 + record[32]]
        start, end = struct.unpack_from("<I", record, 2)[0] * 2048, struct.unpack_from("<I", record, 10)[0]
        if start + end > len(iso):
            raise ValueError(f"Extent beyond disc: {name!r}")
        if not record[25] & 2:
            result[name.decode("ascii")] = iso[start:start + end]
        offset += size
    return result


def verify(iso_path, modules):
    data = iso_path.read_bytes()
    if len(data) % 2048 or data[:16] != b"SEGADISCSYSTEM  ":
        raise ValueError("Invalid Sega CD boot sector")
    pvd = data[32768:34816]
    if pvd[:7] != b"\x01CD001\x01":
        raise ValueError("ISO9660 primary volume descriptor missing")
    directory_record = pvd[156:]
    entries = directory(data, int.from_bytes(directory_record[2:6], "little"),
                        int.from_bytes(directory_record[10:14], "little"))
    expected = {p.name.upper() + ";1": p.read_bytes() for p in modules.iterdir() if p.is_file()}
    if entries != expected or not {"SPX.SMD;1", "IPX.MMD;1", "S001.MMD;1"} <= entries.keys():
        raise ValueError("ISO program contents differ from linked modules or boot files are missing")
    for name, payload in entries.items():
        if name.endswith(".MMD;1"):
            dest = int.from_bytes(payload[2:6], "big")
            start = int.from_bytes(payload[8:12], "big")
            base = dest or 0x200100
            if len(payload) > 0x40000 or not base <= start < base + len(payload) - 256:
                raise ValueError(f"{name}: program entry or module size outside Word RAM loader limits")
        if name != "SPX.SMD;1" and name.encode() + b"\0" not in entries["SPX.SMD;1"]:
            raise ValueError(f"{name} is unreachable through the sub-CPU file table")
    print(f"Verified boot header and {len(expected)} ISO9660 files byte-for-byte, including SPX and all scene entry points")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
