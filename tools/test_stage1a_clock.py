"""Exercise the STG1A countdown, BRAM write and cold Continue on NTSC."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys

from PIL import Image

from compare_stg1a_room2_live import target_rgb3
from compare_stg1a_room2_samples import movie_png_frames
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import STG1A, latest_checkpoint
from test_title_menu_integration import crc16_ccitt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--room', type=int, choices=(0, 3), default=0)
    parser.add_argument('--movie', type=Path, required=True)
    args = parser.parse_args()
    native = movie_png_frames(args.movie, set(range(2200, 2800, 60)))
    digits = {(2 - (frame - 2200) // 60) % 10: image.crop((232, 31, 240, 39))
              for frame, image in native.items()}
    kernel = symbols(args.artifacts / 'build', 'ipx')
    stage = symbols(args.artifacts / 'build', 'stage1a')
    args.output.mkdir(parents=True, exist_ok=False)
    save = args.output / 'save'
    save.mkdir()
    bram = save / 'scd_U.brm'
    data = bytearray(args.bram.read_bytes())
    slot = latest_checkpoint(data)
    struct.pack_into('>BBHH', data, slot + 4, STG1A, 1, 0x8020 | args.room << 11, 208)
    # A non-round value catches both second rounding and resetting on load.
    initial = 16327
    struct.pack_into('>H', data, slot + 60, initial + 1)
    struct.pack_into('>H', data, slot + 62, crc16_ccitt(data[slot:slot + 62]))
    bram.write_bytes(data)

    def run(name, events, frames):
        out = args.output / name
        command = [sys.executable, str(Path(__file__).with_name('test_megacd_libretro.py')),
                   '--core', str(args.core), '--system', str(args.system), '--cue', str(args.cue),
                   '--output', str(out), '--save-dir', str(save), '--frames', '2740',
                   '--script-only', '--no-audio-file', '--expect-video', 'ntsc',
                   '--event', '600:start:4', '--event', '2230:down:4', '--event', '2270:start:4']
        for event in events:
            command.extend(('--event', event))
        for frame in frames:
            command.extend(('--capture-ram', str(frame), '--capture', str(frame)))
        with (args.output / (name + '.log')).open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
        samples = {}
        for frame in frames:
            ram = (out / f'ram_{frame:04d}.bin').read_bytes()
            samples[frame] = dict(scene=ram[kernel['next_module'] ^ 1],
                                  ticks=struct.unpack_from('<H', ram, kernel['campaign_clock'])[0],
                                  time=struct.unpack_from('<H', ram, stage['clock_displayed'])[0])
        return samples

    first = run('write', ['2550:start:4'], (2200, 2300, 2420, 2480, 2549, 2700))
    written = bram.read_bytes()
    current = latest_checkpoint(written)
    saved = struct.unpack_from('>H', written, current + 60)[0] - 1
    reboot = run('reboot', [], (2200, 2300, 2420, 2480, 2549))
    report = dict(initial=initial, first=first, saved=saved, reboot=reboot)
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    # The BIOS can relocate both files. Identify a new write by sequence.
    sequence = struct.unpack_from('>H', data, slot + 10)[0]
    assert struct.unpack_from('>H', written, current + 10)[0] == (sequence + 1) % 65536
    assert written[current + 4] == STG1A
    assert written[current + 12:current + 60] == data[slot + 12:slot + 60]
    assert saved == first[2549]['ticks'] - 1
    for name, samples, ticks in (('write', first, initial), ('reboot', reboot, saved)):
        assert samples[2200]['ticks'] == 18000
        assert samples[2300]['ticks'] == ticks
        assert samples[2420]['ticks'] - samples[2480]['ticks'] == 60
        for frame in (2420, 2480, 2549):
            row = samples[frame]
            assert row['scene'] == STG1A
            # Each VBlank renders the value just before this update.
            assert row['time'] == (row['ticks'] + 60) // 60
            image = Image.open(args.output / name / f'frame_{frame:04d}.png').convert('RGB')
            for column, digit in enumerate(f"{row['time']:03d}"):
                for y in range(8):
                    for x in range(8):
                        expected = tuple(c // 36 for c in digits[int(digit)].getpixel((x, y)))
                        actual = target_rgb3(image.getpixel((216 + column * 8 + x, 32 + y)))
                        assert expected == actual, (name, frame, column, x, y, expected, actual)
    print(f'PASS: room {args.room}, {saved} ticks restored, inventory and 6 TIME images')


if __name__ == '__main__':
    main()
