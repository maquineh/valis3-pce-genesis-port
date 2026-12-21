"""Check every English subtitle against the actual Genesis Plus GX image."""
import argparse
import ast
import ctypes as ct
from pathlib import Path
import re
import struct
import sys

import numpy as np

import test_megacd_libretro as retro
from stg1a_roof_route import ROOF_EVENTS

SRC = Path(__file__).resolve().parents[1] / 'game/src'


def line_spacing(track):
    return 8 if track in (8,10,12,18,19,20) else 16


def caption_top(track,rows):
    return 32-rows*line_spacing(track)


def subtitles():
    font = {' ': [0]*8}
    for line in (SRC/'story_font.h').read_text().splitlines():
        if line.startswith('  ['):
            ch = ast.literal_eval(line[3:line.index("-' '")])
            rows = list(map(int, line.split('{')[1].split('}')[0].split(',')))
            font[ch] = rows + [0]*(8-len(rows))
    chapter = 0
    for line in (SRC/'story_english.h').read_text().splitlines():
        if match := re.match(r'static const StoryCue story(\d+)\[', line):
            chapter = int(match[1])
            prev = 0
        if match := re.match(r'  \{(\d+), (\d+), (".*")\}', line):
            start, end = map(int, match.groups()[:2])
            assert prev <= start < end
            prev = end
            lines = ast.literal_eval(match[3]).split('\n')
            assert 1 <= len(lines) <= 2
            mask = np.zeros((32, 256), dtype=bool)
            top=caption_top(chapter,len(lines))
            for y,text in zip(range(top,32,line_spacing(chapter)),lines,strict=True):
                assert 0 < len(text) <= 30, text
                x = 8*((32-len(text))//2) + 1
                for ch in text:
                    for dy, bits in enumerate(font[ch]):
                        mask[y+dy, x:x+5] = [bits & bit for bit in (16, 8, 4, 2, 1)]
                    x += 8
            yield chapter, start, end, mask, len(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--rescue', action='store_true')
    parser.add_argument('--pal', action='store_true')
    args = parser.parse_args()
    sym = (args.artifacts/'build/player.mmd.elf.sym').read_text()
    timer = int(re.search(r'^(\w+) b elapsed$', sym, re.M)[1], 16) & 65535
    events = ['600:start:4', '2325:start:4']
    if args.rescue:
        from stg1a_roof_route import pal_roof
        events += ['2230:left:4', '2255:left:4', '2280:left:4', *(pal_roof() if args.pal else ROOF_EVENTS)]
    cues = {n: [] for n in ([12] if args.rescue else range(6, 12))}
    for n, start, end, mask, rows in subtitles():
        if n in cues:
            cues[n].append((start, end, mask, rows))
    seen = set()
    failed = set()
    address = None
    started = set()

    def before(core, frame):
        nonlocal address
        if frame == 2300:
            address = core.retro_get_memory_data(2)

    def after(frame, video):
        if not address or not video or frame % 5:
            return
        track = ct.c_ubyte.from_address(address+0xf501).value - 7
        width, height, pitch, fmt, pixels = video
        if track not in cues or width != 256:
            return
        hi, lo = struct.unpack('<HH', ct.string_at(address+timer, 4))
        t = ((hi << 16) | lo)/3255 - 4
        # IPX announces the next module before loading its code and clearing
        # BSS. Do not read the previous chapter's end time as a new cue.
        if t < 1:
            started.add(track)
        if track not in started:
            return
        for start, end, mask, rows in cues[track]:
            # Sample the central half to exclude VBlank boundaries and cuts.
            if abs(t - (start+end)/2) > (end-start)/4:
                continue
            key = track, start
            assert fmt == 2 and height == 224
            rgb = np.frombuffer(pixels, '<u2').reshape(height, pitch//2)
            white = (rgb[192:224, :256] >> 11) >= 27
            top = caption_top(track,rows)
            if not np.array_equal(white[top:], mask[top:]):
                if key not in failed:
                    print('Mismatch', key, frame, int(white.sum()), int(mask.sum()))
                    retro.write_png(args.output/f'error_{track}_{start}.png', video)
                failed.add(key)
            elif key not in seen:
                retro.write_png(args.output/f'caption_{track}_{start}.png', video)
                seen.add(key)
            break

    sys.argv = ['test', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output),
                '--script-only', '--expect-video', 'pal' if args.pal else 'ntsc', '--frames',
                '12500' if args.rescue else '17300', '--no-audio-file']
    for event in events:
        sys.argv.extend(['--event', event])
    retro.main(before_frame=before, after_frame=after)
    expected = {(n, cue[0]) for n, group in cues.items() for cue in group}
    assert seen == expected and not failed, (expected-seen, failed)
    print('PASS', len(seen), 'subtitles on tracks', sorted(cues))


if __name__ == '__main__':
    main()
