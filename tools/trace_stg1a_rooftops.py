"""Reproduce the STG1A rooftop route and measure its native Mednafen trace."""
import argparse
import json
import struct
from itertools import groupby
from pathlib import Path

import numpy as np

FIRST = 1950
BOSS_START = 3845


def movie(source, target):
    """Preserve the original opening and change only controller 1."""
    data = bytearray(source.read_bytes())
    start = struct.unpack_from('<I', data, 20)[0]
    if data[:8] != b'MDFNSVST' or len(data) - start != 20000 * 11:
        raise ValueError('Expected the STG1A recording with two input polls per frame')
    for t in range(2640, 5950):
        key = 32
        if any(a <= t < a + 20 for a in (2655, 2689, 2743, *range(2807, 3370, 64))):
            key |= 1
        if 3378 <= t < 3800 and (t - 3378) % 35 < 3:
            key |= 72
        if t >= 3800 and (t - 3800) % 26 < 3:
            key |= 2
        for poll in (2*t, 2*t+1):
            data[start + 11*poll + 1] = key
    target.write_bytes(data)


def measure(path):
    """Read the STG1A_ROOFTOPS stream, with one VRAM sample per eight frames."""
    columns, spawns, player = {}, [], []
    previous = set()
    with path.open('rb') as stream:
        expected = FIRST
        while header := stream.read(4):
            frame, = struct.unpack('<I', header)
            if frame != expected:
                raise ValueError(f'Expected frame {expected}, read {frame}')
            expected += 1
            if frame % 8 == 0:
                bat = np.frombuffer(stream.read(65536), dtype='<u2').reshape(-1, 64)
            stream.seek(1536, 1)  # SAT and palette
            ram = stream.read(8192)
            if len(ram) != 8192:
                raise ValueError(f'Truncated RAM at frame {frame}')
            cx, cy = (v // 16 for v in struct.unpack_from('<HH', ram, 0x9e6))
            if cy != 512 or ram[0x379] not in (3, 4):
                continue

            def pos(slot):
                return [(ram[lo + slot] + 256*ram[lo+25+slot]) / 16
                        for lo in (0x568, 0x536)]

            x, y = pos(0)
            player.append([frame, x, y, cx, cy, ram[0x379]])
            active = {(i, ram[0x9cd+i]) for i in range(1, 25)
                      if ram[0x3f1+i] and ram[0x9cd+i] in (2, 3, 4, 8, 9)}
            for slot, kind in sorted(active - previous):
                spawns.append(dict(frame=frame, slot=slot, kind=kind,
                                   player_x=x, position=pos(slot)))
            previous = active
            if frame % 8 or frame > 3888:
                continue
            # Only sample fully visible columns. BAT wraps at 512 pixels.
            # $21DC is the repeated rooftop lip, 8 px above the foot anchor.
            for col in range((cx+7)//8, (cx+256)//8):
                rows = np.flatnonzero(bat[10:29, col % 64] == 0x21dc)
                height = int((rows[0]+10)*8) if len(rows) else None
                columns.setdefault(col, height)

    if sorted(columns) != list(range(256)):
        raise ValueError('The recorded route does not cover the 2048 px playfield')
    spans = []
    for floor, group in groupby(range(256), key=columns.get):
        run = list(group)
        spans.append([8*run[0], 8*(run[-1]+1), floor])
    if not any(s['kind'] == 8 and s['frame'] == BOSS_START for s in spawns):
        raise ValueError('Boss trigger differs from the measured route')
    if not any(p[-1] == 4 for p in player):
        raise ValueError('Missing transition to room 4')
    return dict(camera_y=512, spans_x0_x1_local_y=spans, actors=spawns,
                first_room4=next(p[0] for p in player if p[-1] == 4),
                player_frame_x_y_camera_x_camera_y_room=player)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('movie', 'measure'))
    cli.add_argument('source', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    if args.mode == 'movie':
        movie(args.source, args.output)
    else:
        report = measure(args.source)
        args.output.write_text(json.dumps(report, separators=(',', ':')) + '\n')
        print(report['spans_x0_x1_local_y'])
        print('First room 4 frame', report['first_room4'])
