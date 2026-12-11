#!/usr/bin/env python3
"""Compare the left Type 22 SAT piece in a consecutive PAL capture with PCE."""

import argparse
import csv
import json
from pathlib import Path


def source_position(trace):
    for sprite in trace["source_sat"]:
        if sprite["pattern"] == 480 and sprite["screen_x"] == 14:
            y = sprite["screen_y"]
            if y >= 512:
                y -= 1024
            if -32 < y < 240:
                return sprite["screen_x"], y
            break
    return None


def target_position(snapshot, tile):
    for sprite in snapshot["sprites"]:
        if (sprite["tile"] == tile
                and -sprite["h"] < sprite["y"] < snapshot["dimensions"][1]):
            return sprite["x"], sprite["y"]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pce_trace", type=Path)
    parser.add_argument("pal_snapshots", type=Path)
    parser.add_argument("csv_output", type=Path)
    parser.add_argument("--type22-tile", type=int, default=1112,
                        help="first Type 22 tile (1109 for older captures)")
    args = parser.parse_args()

    source = {
        row["source_update"]: row
        for row in json.loads(args.pce_trace.read_text())["traces"]
    }
    snapshots = json.loads(args.pal_snapshots.read_text())
    rows = []
    for previous, current in zip(snapshots, snapshots[1:]):
        # The current SAT was built in the preceding host iteration. That
        # iteration may have advanced one or two source updates.
        update = previous["room2_tick"]
        if not 0 < update < current["room2_tick"] or not current["display"]:
            continue
        if current["frame"] != previous["frame"] + 1:
            raise ValueError(f"Missing PAL frame before {current['frame']}")
        expected = source_position(source[update])
        actual = target_position(current, args.type22_tile)
        rows.append({
            "pal_frame": current["frame"],
            "current_tick": current["room2_tick"],
            "pce_update": update,
            "pce_x": expected[0] if expected else None,
            "pce_y": expected[1] if expected else None,
            "pal_x": actual[0] if actual else None,
            "pal_y": actual[1] if actual else None,
            "match": expected == actual,
        })

    if not rows:
        raise ValueError("No consecutive area 3 frames with advancing script")
    with args.csv_output.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    mismatched = sum(not row["match"] for row in rows)
    print(f"{len(rows) - mismatched}/{len(rows)} pairs match, "
          f"{sum(row['pce_y'] is not None for row in rows)} with the piece visible")
    return bool(mismatched)


if __name__ == "__main__":
    raise SystemExit(main())
