#!/usr/bin/env python3
"""Check Mega Drive VDP allocations that are live at the same time."""

import argparse
from dataclasses import dataclass
from itertools import combinations


VRAM_BYTES = 0x10000
TILE_BYTES = 32


@dataclass(frozen=True)
class Allocation:
    name: str
    start: int
    end: int


def parse_allocation(value: str, unit: int) -> Allocation:
    try:
        name, first, count = value.split(":")
        start = int(first, 0) * unit
        length = int(count, 0) * unit
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "expected NAME:FIRST:COUNT with decimal or 0x-prefixed numbers"
        ) from exc

    if not name or start < 0 or length <= 0 or start + length > VRAM_BYTES:
        raise argparse.ArgumentTypeError("allocation must fit in 64 KiB of VRAM")
    return Allocation(name, start, start + length)


def address_range(start: int, end: int) -> str:
    return f"${start:04X}-${end - 1:04X}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiles", action="append", dest="allocations",
                        type=lambda value: parse_allocation(value, TILE_BYTES),
                        metavar="NAME:FIRST_TILE:TILE_COUNT")
    parser.add_argument("--table", action="append", dest="allocations",
                        type=lambda value: parse_allocation(value, 1),
                        metavar="NAME:BYTE_ADDRESS:BYTE_COUNT")
    args = parser.parse_args()
    if not args.allocations:
        parser.error("provide at least one --tiles or --table allocation")

    allocations = sorted(args.allocations, key=lambda item: item.start)
    for item in allocations:
        print(f"{item.name}: {address_range(item.start, item.end)}")

    failed = False
    for left, right in combinations(allocations, 2):
        start, end = max(left.start, right.start), min(left.end, right.end)
        if start < end:
            failed = True
            print(f"Overlap: {left.name} / {right.name}, "
                  f"{address_range(start, end)} ({end - start} bytes)")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
