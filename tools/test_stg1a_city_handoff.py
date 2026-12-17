"""Compare the Genesis street and direct STG1A routes on Genesis Plus GX.

The last input ends on entry. The meeting, jump and transformation must
complete even with the controller fully released.
"""
import argparse
import ctypes as ct
import hashlib
import json
from pathlib import Path
import struct
import sys
import wave

import numpy as np
from PIL import Image
from scipy.signal import correlate

import test_megacd_libretro as retro


def has_frame(raw, pitch):
    # Both long edges of the silver border, excluding the bevels.
    for y in (60, 131):
        row = struct.unpack_from('<208H', raw, pitch*y+48)
        if row[0] < 0xc000 or len(set(row)) != 1:
            return False
    return True


def check_jump(output):
    # Locate the pink outfit in the rendered frames. Standing, running,
    # at the apex and descending must all have distinct screen positions.
    for tick, expected_x, expected_y in ((315, 74, 165), (340, 112, 165),
                                         (364, 150, 97), (380, 174, 157)):
        rgb = np.asarray(Image.open(output/f'jump-{tick}.png').convert('RGB'))
        r, g, b = rgb[48:, :195].transpose(2, 0, 1)
        y, x = np.where((r > 200) & (b > 95) & (g < 130))
        assert len(x) > 90, ('missing Yuko', tick)
        assert abs((int(x.min())+int(x.max()))/2 - expected_x) <= 2, tick
        assert abs(int(y.min())+48 - expected_y) <= 2, tick


def check_scream(output, frame):
    voice = Path(__file__).resolve().parents[1]/'game/res/audio/city_cham.pcm'
    samples = np.fromfile(voice, dtype=np.uint8)[32000:-2].astype(float)
    samples = np.where(samples < 128, -samples, samples-128)
    # RF5C164 playback clock, including the rounded frequency register.
    hz = 12500000 / 384 * 462 / 2048
    assert 1.0 < len(samples)/hz < 1.2
    with wave.open(str(output/'audio.wav'), 'rb') as audio:
        rate = audio.getframerate()
        pcm = np.interp(np.arange(0, len(samples), hz/rate), np.arange(len(samples)), samples)
        start = round((frame-6)*rate/59.923)
        audio.setpos(start)
        recorded = np.frombuffer(audio.readframes(2*rate), '<i2').reshape(-1, 2).mean(1)
    scores = correlate(recorded, pcm, mode='valid')
    i = int(scores.argmax())
    strength = scores[i]/np.linalg.norm(pcm)/np.linalg.norm(recorded[i:i+len(pcm)])
    offset = (start+i)*59.923/rate-frame
    print('Cham scream', round(strength, 3), 'offset', round(offset, 2), 'frames')
    assert strength > .4 and abs(offset-24) < 4
    # A truncated clip or a repeated gasp must not pass on the attack alone.
    tail = slice(round(.60*rate), round(.90*rate))
    assert np.corrcoef(pcm[tail], recorded[i:i+len(pcm)][tail])[0, 1] > .3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--direct', action='store_true', help='Record the STG1A reference')
    parser.add_argument('--reference', type=Path, help='Direct run timeline.json')
    parser.add_argument('--skip-intro', action='store_true')
    args = parser.parse_args()
    if not args.direct and not args.reference:
        parser.error('Run with --direct first, then supply --reference')
    lines = (args.artifacts/'build/stage1a.mmd.elf.sym').read_text().splitlines()
    sym = {v[2]: int(v[0], 16) & 65535 for line in lines
           if len(v := line.split()) == 3 and v[1] == 'b'}
    events = ['600:start:4']
    if args.direct:
        events += ['2230:left:4', '2255:left:4', '2280:left:4', '2340:start:4']
        walk, steps = 2540, 500
    else:
        events += ['2325:start:4']
        if args.skip_intro:
            events += ['2920:start:4']
        walk, steps = (3280 if args.skip_intro else 17300), 810
    events.append(f'{walk}:right:{steps}')
    addr = first = hud = None
    timeline, scenes, pages = [], [], []
    street = 0
    reached_roof = False
    last_box = -1

    def before(core, frame):
        nonlocal addr
        if frame == 2300:
            addr = core.retro_get_memory_data(2)

    def after(frame, image):
        nonlocal first, reached_roof, street, last_box, hud
        if not addr or not image:
            return
        scene = ct.c_ubyte.from_address(addr+0xf501).value
        if not scenes or scenes[-1] != scene:
            scenes.append(scene)
        w, h, pitch, fmt, raw = image
        if scene == 2 and w == 256 and has_frame(raw, pitch):
            street += 1
            if street == 60:
                retro.write_png(args.output/'street.png', image)
        if scene != 11 or frame < walk or reached_roof:
            return

        def word(name):
            return ct.c_ushort.from_address(addr+sym[name]).value

        meeting = word('stage1a_room1_event_tick')
        fall = word('stage1a_room2_script_tick')
        if fall == 1027 and w == 320 and word('roof_boss') == 1992:
            if first and frame > first+3400:
                reached_roof = True
            return
        if w != 256:
            return
        assert (h, fmt) == (224, 2)
        framed = has_frame(raw, pitch)
        if first is None:
            if not framed or meeting or fall:
                return
            first = frame
            hud = raw[:pitch*48]
        if framed:
            if last_box+1 != frame:
                pages.append([meeting, fall, frame-first, 0])
            last_box = frame
            pages[-1][3] += 1
            if pages[-1][3] == 41:
                retro.write_png(args.output/f'page-{len(pages):02}.png', image)
        if not fall and meeting < 412:
            assert raw[:pitch*48] == hud, ('HUD overlap', frame, meeting)
        if not fall and meeting in (315, 340, 364, 380):
            retro.write_png(args.output/f'jump-{meeting}.png', image)
        # Compare all visible pixels below the route-specific HUD clock.
        data = b''.join(raw[y*pitch:y*pitch+512] for y in range(48, h))
        timeline.append([meeting, fall, hashlib.sha256(data).hexdigest()])

    sys.argv = ['test', '--core', str(args.core), '--system', str(args.system),
                '--cue', str(args.cue), '--output', str(args.output), '--script-only',
                '--expect-video', 'ntsc', '--frames', str(walk+4900)]
    for event in events:
        sys.argv.extend(['--event', event])
    retro.main(before_frame=before, after_frame=after)
    print('Route', scenes, 'street', street, 'meeting', first, 'pages', pages, 'roof', reached_roof)
    assert first and first >= walk+steps and reached_roof
    expected_cues = [(0, 0)]*5 + [(87, 0), (188, 0), (188, 0),
                                  (216, 0), (282, 0), (412, 705)]
    assert [(m, f) for m, f, _, _ in pages] == expected_cues
    # Recorded longplay, seconds relative to the first meeting page at 7:22.7.
    for page, seconds in zip(pages, (0, 3.3, 7.1, 10.4, 14.1, 17.8,
                                     21.7, 24, 26.3, 29.5, 45.5)):
        assert abs(page[2]/59.923-seconds) < .5, (page, seconds)
    assert 345 <= pages[-1][-1] <= 365
    check_jump(args.output)
    check_scream(args.output, first+pages[5][2])
    if not args.direct:
        assert 145 <= street <= 160 and scenes[-2:] == [2, 11]
    (args.output/'timeline.json').write_text(json.dumps(timeline))
    if args.reference:
        expected = json.loads(args.reference.read_text())
        assert len(timeline) == len(expected), (len(timeline), len(expected))
        for i, (found, ref) in enumerate(zip(timeline, expected)):
            assert found == ref, (i, found, ref)
        print('PASS:', len(timeline), 'matching playfield frames')


if __name__ == '__main__':
    main()
