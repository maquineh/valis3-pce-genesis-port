#!/usr/bin/env python3
"""Verify the recorded save chain from the original STG1A mc1 to area 4."""
import argparse
import json
from pathlib import Path

from pce_input_oracle import DEFAULT_STATE, ROOT, digest, identity
from pce_state import decompress, parse_sections


def verify(root, original):
    if digest(original.read_bytes()) != 'e102458a5ed9241d11cfea52fc13a92b53d7a65a5982503b4b49dd70c7962614':
        raise ValueError('Expected the original project STG1A mc1, not a newer capture')
    previous = original
    edges = []
    for directory, endpoint, frame in (
        ('hud-source', 'frame-0840.state.gz', 840),
        ('room1-script', 'end.state.gz', 1280),
        ('room2-script', 'end.state.gz', 1251),
        ('room3-entry', 'frame-0030.state.gz', 30),
    ):
        folder = root / directory
        trace_path = folder / 'trace.json'
        trace = json.loads(trace_path.read_text())
        raw = decompress(previous)
        fields = parse_sections(raw)
        assert trace['source_state_sha256'] == digest(raw), (directory, 'parent state')
        assert trace['imported'] == identity(fields), (directory, 'imported fields')
        target = folder / endpoint
        output = decompress(target)
        final = parse_sections(output)
        for name, section, key, size in (
            ('base-ram.bin', 'MAIN', 'BaseRAM', 8192),
            ('sat.bin', 'VDC', 'SAT', 512),
        ):
            data = (folder / name).read_bytes()
            assert data[:size] == fields[section][key][2], (directory, name, 'first frame')
            assert data[frame*size:(frame+1)*size] == final[section][key][2], (directory, name, 'last frame')
        record = trace['frames'][frame]
        assert record['frame'] == frame
        if 'state_sha256' in record:
            assert record['state_sha256'] == digest(output)
        edges.append({'trace': str(trace_path), 'trace_sha256': digest(trace_path.read_bytes()),
                      'input_state': str(previous), 'input_raw_sha256': digest(raw),
                      'output_state': str(target), 'output_raw_sha256': digest(output),
                      'frame': frame, 'core_sha256': trace['core_sha256'],
                      'cue_sha256': trace['cue_sha256'], 'imported': trace['imported']})
        previous = target
    assert len({row['core_sha256'] for row in edges}) == 1
    assert len({row['cue_sha256'] for row in edges}) == 1
    return {'scope': 'Hashes, imported machine fields and recorded RAM/SAT endpoints; not a new continuous replay.',
            'original': str(original), 'original_file_sha256': digest(original.read_bytes()),
            'adaptation': 'Remove the RGB preview and rename INP0..4 to JOY0..4; verify eight machine fields after import.',
            'edges': edges, 'verified': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT / 'build/pce_parity/input')
    parser.add_argument('--original', type=Path, default=DEFAULT_STATE)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.root, args.original)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(f'PASS: {len(result["edges"])} save-chain edges; original mc1 verified')
