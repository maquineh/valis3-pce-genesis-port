#!/usr/bin/env python3
"""Generate a Mega Drive actor replay table from the STG1A PCE SAT trace."""
import argparse
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pce_screen_y(value):
    """Convert the HuC6280 SAT's wrapped 10-bit Y coordinate to signed pixels."""
    return value - 1024 if value >= 512 else value


def source_anchor(trace_row, components):
    components_by_pattern = {}
    for component in components:
        components_by_pattern.setdefault(component['pattern'], []).append(
            (component['x'], component['y']))

    candidates = []
    for entry in trace_row['source_sat']:
        for component_x, component_y in components_by_pattern.get(
                entry['pattern'], ()):
            candidates.append((entry['screen_x'] - component_x,
                               pce_screen_y(entry['screen_y']) - component_y))
    if not candidates:
        return None

    counts = Counter(candidates)
    anchor, count = counts.most_common(1)[0]
    if len(counts) > 1 and count == counts.most_common(2)[1][1]:
        raise ValueError(
            f"update {trace_row['source_update']}: ambiguous actor anchor {counts}")
    return anchor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace', type=Path, required=True,
                        help='full source trace produced by the PCE room-2 capture')
    parser.add_argument('--event-report', type=Path, required=True,
                        help='event extraction report containing PCE SAT components')
    parser.add_argument('--output', type=Path,
                        default=ROOT / 'game/src/stage1a_room2_actor_replay.h')
    args = parser.parse_args()

    trace = json.loads(args.trace.read_text(encoding='utf-8'))['traces']
    source_updates = {row['source_update']: row for row in trace}
    report = json.loads(args.event_report.read_text(encoding='utf-8'))
    components = {}
    for obj in report['objects']:
        for frame in obj['extracted_frames']:
            components[(obj['object_type'], frame['id'])] = frame['components']

    rows = [(0, 0, 0, 0, 0, 0)]
    type20_absent = 0
    for update in range(1, max(source_updates) + 1):
        trace_row = source_updates[update]
        objects = {obj['type']: obj for obj in
                   trace_row['runtime_state']['event_objects_22_23']}
        frame19 = objects[19]['frame']
        frame20 = objects[20]['frame']
        anchor19 = source_anchor(
            trace_row, components[(19, frame19)])
        anchor20 = source_anchor(
            trace_row, components[(20, frame20)])
        anchor22 = source_anchor(trace_row, components[(22, 125)])
        if anchor19 is None or anchor22 is None:
            raise ValueError(f'update {update}: Type 19 or Type 22 SAT data is missing')
        if anchor19[0] != 168 or anchor22[0] != 72:
            raise ValueError(
                f'update {update}: unexpected screen X anchors {anchor19}, {anchor22}')
        if anchor20 is None:
            active = 0
            y20 = 0
            type20_absent += 1
        else:
            if anchor20[0] != 168:
                raise ValueError(
                    f'update {update}: unexpected Type 20 screen X {anchor20[0]}')
            active = 1
            y20 = anchor20[1]
        rows.append((anchor19[1], y20, anchor22[1], frame19, frame20, active))

    packed_rows = []
    for y19, y20, y22, frame19, frame20, active in rows:
        if not -32 <= y19 <= 223 or not 0 <= y20 <= 511 or not 0 <= y22 <= 511:
            raise ValueError(f'actor Y coordinate is outside packed range: '
                             f'{y19}, {y20}, {y22}')
        if frame19 >= 128 or frame20 >= 128:
            raise ValueError(f'actor frame ID cannot reserve its high bit: '
                             f'{frame19}, {frame20}')
        packed_rows.append((
            y19 + 32, y20 & 0xFF, y22 & 0xFF,
            frame19 | ((y22 >> 1) & 0x80),
            frame20 | ((y20 >> 1) & 0x80), active))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '#ifndef VALIS3_STAGE1A_ROOM2_ACTOR_REPLAY_H',
        '#define VALIS3_STAGE1A_ROOM2_ACTOR_REPLAY_H',
        '',
        '/* Generated from the PCE source SAT trace and extracted frame descriptors. */',
        f'#define STAGE1A_ROOM2_ACTOR_REPLAY_COUNT {len(rows)}',
        '#define STAGE1A_ROOM2_ACTOR_REPLAY_TYPE20_ACTIVE 0x01',
        '#define STAGE1A_ROOM2_TYPE19_SCREEN_X 168',
        '#define STAGE1A_ROOM2_TYPE20_SCREEN_X 168',
        '#define STAGE1A_ROOM2_TYPE22_SCREEN_X 72',
        '',
        'typedef struct {',
        '  u8 type19_y_plus32, type20_y_low, type22_y_low;',
        '  u8 type19_frame_hi_y22, type20_frame_hi_y20, flags;',
        '} Stage1ARoom2ActorReplayPacked;',
        '',
        'static const Stage1ARoom2ActorReplayPacked stage1a_room2_actor_replay[',
        '  STAGE1A_ROOM2_ACTOR_REPLAY_COUNT] = {',
    ]
    lines.extend('  {%d, %d, %d, %d, %d, %d},' % row for row in packed_rows)
    lines.extend(['};', '', '#endif', ''])
    args.output.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {args.output}: {len(rows) - 1} source updates; '
          f'Type 20 absent from SAT for {type20_absent} updates.')


if __name__ == '__main__':
    main()
