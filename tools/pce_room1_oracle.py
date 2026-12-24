"""Capture a retail scripted room, advancing each dialogue after 80 frames.

This is a recorded execution, not a replacement for the retail dispatcher.
Its input schedule, machine identity, per-frame RAM and displayed pages are
saved so the target can be compared to the same source sequence.
"""
import argparse
import gzip
import json
from pathlib import Path

from pce_input_oracle import Core, digest, identity, ppm, ROOT
from pce_state import decompress, parse_sections


def capture(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    raw = decompress(args.state)
    original = identity(parse_sections(raw))
    core = Core(args.core, args.bios_dir, args.cue)
    try:
        core.load_state(raw)
        if identity(parse_sections(core.state())) != original:
            raise ValueError('Retail state did not round-trip through the core')
        trace = {'state_file': str(args.state), 'source_state_sha256': digest(raw),
                 'cue_sha256': digest(args.cue.read_bytes()),
                 'core_sha256': digest(args.core.read_bytes()), 'imported': original,
                 'dialogue_pages': [], 'inputs': [], 'frames': []}
        dialogue_wait = release = 0
        with (out / 'base-ram.bin').open('wb') as base, (out / 'sat.bin').open('wb') as sat:
            for frame in range(args.frames + 1):
                if frame:
                    core.polls = 0
                    core.audio.clear()
                    core.video = None
                    core.lib.retro_run()
                state = core.state()
                fields = parse_sections(state)
                ram = fields['MAIN']['BaseRAM'][2]
                base.write(ram)
                sat.write(fields['VDC']['SAT'][2])
                mode, room = ram[0x362], ram[0x379]
                trace['frames'].append({'frame': frame, 'mode': mode, 'room': room,
                                        'script': ram[0x1044], 'input': core.mask})
                if room == args.finish_room and (args.finish_character is None or ram[0x378] == args.finish_character):
                    (out / 'end.state.gz').write_bytes(gzip.compress(state, mtime=0))
                    break
                if release:
                    release -= 1
                    core.mask = 0
                elif mode == 3:
                    dialogue_wait += 1
                    if dialogue_wait >= 80 and core.video:
                        page = len(trace['dialogue_pages'])
                        image = out / f'dialogue-{page:02}.ppm'
                        image.write_bytes(ppm(core.video, core.pixel_format))
                        trace['dialogue_pages'].append({'page': page, 'frame': frame,
                                                        'sha256': digest(image.read_bytes())})
                        core.mask = 0x100
                        trace['inputs'].append(frame + 1)
                        dialogue_wait = 0
                        release = 2
                else:
                    dialogue_wait = 0
                    core.mask = 0
            else:
                raise ValueError('The requested room and character were not reached')
        (out / 'trace.json').write_text(json.dumps(trace, indent=2) + '\n')
        print(f"{out}: {frame} frames, {len(trace['dialogue_pages'])} dialogue pages, room {args.finish_room} reached")
    finally:
        core.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', type=Path, default=ROOT / 'build/extracted/beetle-pce-libretro/mednafen_pce_libretro.so')
    parser.add_argument('--bios-dir', type=Path, default=ROOT)
    parser.add_argument('--cue', type=Path, default=ROOT / 'build/retail/Valis III (Japan).cue')
    parser.add_argument('--state', type=Path, default=ROOT / 'build/pce_parity/input/hud-source/frame-0840.state.gz')
    parser.add_argument('--frames', type=int, default=4000)
    parser.add_argument('--finish-room', type=int, default=2)
    parser.add_argument('--finish-character', type=int)
    parser.add_argument('--out', type=Path, default=ROOT / 'build/pce_parity/input/room1-script')
    capture(parser.parse_args())
