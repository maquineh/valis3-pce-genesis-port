#!/usr/bin/env python3
"""Capture the STG1A room-2 palette switch on a US/NTSC Mega CD build.

The build directory must contain the ISO's stage1a.mmd and its matching
stage1a/ipx symbol files. The test checks both the BIOS cache and VDP CRAM
after the switch and saves the adjacent rendered frames for pixel comparison.
"""
import argparse
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

import test_megacd_libretro as harness
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import STG1A, latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


def md_to_gpgx(word):
    return ((word >> 1) & 7) | (((word >> 5) & 7) << 3) | (((word >> 9) & 7) << 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram', 'palette', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--frames', type=int, default=3050)
    parser.add_argument('--diagnostic-unlimited-sprites', action='store_true',
                        help='disable the emulated per-line limit for a diagnostic control')
    parser.add_argument('--dump-vdp', action='store_true',
                        help='save VRAM and VDP registers around the palette switch')
    parser.add_argument('--audit-all-script', action='store_true',
                        help='record the sprite count and pixel width for each room-2 scanline')
    parser.add_argument('--capture-ticks', default='',
                        help='additional comma-separated room-2 ticks to save as PNGs')
    parser.add_argument('--dynamic-track', type=Path,
                        help='generated per-update animated CRAM words')
    parser.add_argument('--dynamic-meta', type=Path,
                        help='native map report containing the animated CRAM slots')
    args = parser.parse_args()
    if bool(args.dynamic_track) != bool(args.dynamic_meta):
        parser.error('--dynamic-track and --dynamic-meta must be supplied together')
    capture_ticks = {int(value) for value in args.capture_ticks.split(',') if value}

    cue_text = args.cue.read_text(encoding='ascii')
    data_file = re.search(r'^FILE "([^"]+)" BINARY$', cue_text, re.M)
    if not data_file:
        raise ValueError('CUE has no binary data track')
    iso = (args.cue.parent / data_file.group(1)).read_bytes()
    module = (args.artifacts / 'disc/stage1a.mmd').read_bytes()
    palette_raw = args.palette.read_bytes()
    if iso.find(module) < 0 or module.find(palette_raw) < 0:
        raise ValueError('ISO, module, and late-palette resource do not match')
    if len(palette_raw) != 130:
        raise ValueError('expected a 64-entry palette resource')
    expected = struct.unpack('>64H', palette_raw[2:])
    dynamic, dynamic_slots, intro_slots = (), [], []
    if args.dynamic_track:
        track = args.dynamic_track.read_bytes()
        if len(track) % 2 or module.find(track) < 0:
            raise ValueError('ISO module and animated palette track do not match')
        dynamic = struct.unpack(f'>{len(track)//2}H', track)
        meta = json.loads(args.dynamic_meta.read_text())
        dynamic_slots = meta['dynamic_cram_indices']
        intro_slots = meta.get('intro_cram_indices', [])
        if intro_slots:
            intro = args.palette.with_name('stage1a_room2_script_intro_pal.bin').read_bytes()
            if len(intro) != 130 or intro not in module:
                raise ValueError('intro palette does not match the module')
            intro_words = struct.unpack('>64H', intro[2:])
        if len(dynamic) != 1028 * len(dynamic_slots):
            raise ValueError('unexpected animated palette track dimensions')
    stage = symbols(args.artifacts / 'build', 'stage1a')
    kernel = symbols(args.artifacts / 'build', 'ipx')

    args.output.mkdir(parents=True, exist_ok=False)
    save = args.output / 'save'
    save.mkdir()
    fixture = bytearray(args.bram.read_bytes())
    slot = latest_checkpoint(fixture)
    struct.pack_into('>BBHH', fixture, slot + 4, STG1A, 1,
                     0x8000 | (2 << 11) | 160, 64)
    # Exercise a pre-clock v3 Continue, whose reserved bytes were both zero.
    struct.pack_into('>H', fixture, slot + 60, 0)
    crc = slot + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, crc, crc16_ccitt(fixture[slot:crc]))
    (save / 'scd_U.brm').write_bytes(fixture)

    rows = []
    sprite_audit = []
    current_core = None
    state = None
    vram_offset = 0x12425
    cram_offset = vram_offset + 0x10000

    def before_frame(core, _frame):
        nonlocal current_core
        current_core = core

    def after_frame(frame, video):
        nonlocal state
        if video is None:
            return
        address = current_core.retro_get_memory_data(2)
        if not address or current_core.retro_get_memory_size(2) < 65536:
            raise RuntimeError('core did not expose 68000 RAM')
        ram = ct.string_at(address, 65536)
        if ram[kernel['next_module'] ^ 1] != STG1A:
            return
        tick = struct.unpack_from('<H', ram, stage['stage1a_room2_script_tick'])[0]
        is_switch = 604 <= tick <= 616
        is_capture = is_switch or tick in capture_ticks
        if not is_capture and not (args.audit_all_script and 0 < tick < 1028):
            return
        if state is None:
            state = ct.create_string_buffer(current_core.retro_serialize_size())
        if not current_core.retro_serialize(state, len(state)):
            raise RuntimeError('could not serialize VDP state')
        data = state.raw
        cram = list(struct.unpack_from('<64H', data, cram_offset))
        cache = list(struct.unpack_from('<64H', ram, 0xFB80))
        regs = data[cram_offset + 0x100:cram_offset + 0x120]
        sat_offset = vram_offset + ((regs[5] & 0x7e) << 9)
        sprites = []
        seen = set()
        slot_index = 0
        while slot_index < 80 and slot_index not in seen:
            seen.add(slot_index)
            y, size_link, attr, x = struct.unpack_from('<4H', data, sat_offset + slot_index * 8)
            sprites.append({'slot': slot_index, 'x': (x & 0x1ff) - 128,
                            'y': (y & 0x3ff) - 128,
                            'width': (((size_link >> 10) & 3) + 1) * 8,
                            'height': (((size_link >> 8) & 3) + 1) * 8,
                            'tile': attr & 0x7ff, 'palette': (attr >> 13) & 3})
            slot_index = size_link & 0x7f
            if not slot_index:
                break
        if args.audit_all_script and (tick != 1027 or
                                      not any(row['tick'] == 1027 for row in sprite_audit)):
            lines = []
            for y in range(224):
                active = [s for s in sprites if s['y'] <= y < s['y'] + s['height']]
                lines.append((len(active), sum(s['width'] for s in active)))
            sprite_audit.append({'frame': frame, 'tick': tick,
                                 'max_sprites': max(count for count, _ in lines),
                                 'max_pixels': max(width for _, width in lines),
                                 'overflow_lines': [y for y, (count, width) in enumerate(lines)
                                                    if count > 20 or width > 320]})
        if 'campaign_clock' in kernel and 0 < tick < 1027:
            clock = struct.unpack_from('<H', ram, kernel['campaign_clock'])[0]
            if clock != 285 * 60:
                raise AssertionError(f'TIME advanced during script tick {tick}: {clock}')
        if not is_capture:
            return
        if args.dump_vdp:
            (args.output / f'vram_{frame:04d}.bin').write_bytes(
                data[vram_offset:vram_offset + 0x10000])
            (args.output / f'vdpregs_{frame:04d}.bin').write_bytes(regs)
            (args.output / f'vsram_{frame:04d}.bin').write_bytes(
                data[cram_offset + 0x80:cram_offset + 0x100])
        image = args.output / f'frame_{frame:04d}.png'
        harness.write_png(image, video)
        expected_frame = list(expected)
        if intro_slots and 0 < tick <= 9:
            expected_frame = list(intro_words)
            for i, slot_index in enumerate(intro_slots):
                expected_frame[slot_index] = dynamic[(tick - 1) * len(dynamic_slots) + i % 2]
        if dynamic and tick > 9:
            for i, slot_index in enumerate(dynamic_slots):
                expected_frame[slot_index] = dynamic[(tick - 1) * len(dynamic_slots) + i]
        expected_cram = [md_to_gpgx(value) for value in expected_frame]
        # The script queues the switch one VBlank ahead of the CRAM write.
        expected_cache = expected if intro_slots and tick == 9 else expected_frame
        rows.append({'frame': frame, 'tick': tick, 'image': str(image),
                     'cache': cache, 'cram': cram, 'sprites': sprites,
                     'cache_mismatches': [i for i in range(64) if cache[i] != expected_cache[i]],
                     'cram_mismatches': [i for i in range(64) if cram[i] != expected_cram[i]]})

    harness.CORE_OPTIONS['genesis_plus_gx_overscan'] = 'disabled'
    if args.diagnostic_unlimited_sprites:
        harness.CORE_OPTIONS['genesis_plus_gx_no_sprite_limit'] = 'enabled'
    sys.argv = ['test_megacd_libretro.py', '--core', str(args.core),
                '--system', str(args.system), '--cue', str(args.cue),
                '--output', str(args.output / 'harness'), '--save-dir', str(save),
                '--frames', str(args.frames), '--script-only', '--no-audio-file',
                '--expect-video', 'ntsc', '--event', '600:start:4',
                '--event', '2230:down:4', '--event', '2270:start:4']
    harness.main(before_frame=before_frame, after_frame=after_frame)
    observed = {row['tick'] for row in rows}
    if not {608, 609, 610, 611, 612}.issubset(observed):
        raise AssertionError(f'palette transition was not fully observed: {sorted(observed)}')
    for row in rows:
        check = ((intro_slots and 1 < row['tick'] <= 9) or 608 <= row['tick'] <= 616 or
                 (dynamic and row['tick'] in capture_ticks and row['tick'] > 10
                  and row['tick'] != 607))
        if check and (row['cache_mismatches'] or row['cram_mismatches']):
            raise AssertionError(f"unexpected palette at frame {row['frame']}: {row}")
    result = {'diagnostic_unlimited_sprites': args.diagnostic_unlimited_sprites,
              'iso_sha256': sha256(iso).hexdigest(),
              'module_sha256': sha256(module).hexdigest(),
              'symbols_sha256': sha256((args.artifacts / 'build/stage1a.mmd.elf.sym').read_bytes()).hexdigest(),
              'palette_sha256': sha256(palette_raw).hexdigest(), 'frames': rows}
    if args.audit_all_script:
        result['sprite_audit'] = sprite_audit
    (args.output / 'report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    if args.audit_all_script:
        missing = set(range(1, 1028)) - {row['tick'] for row in sprite_audit}
        overflow = [row for row in sprite_audit if row['overflow_lines']]
        if missing or overflow:
            raise AssertionError(f'H40 audit: missing ticks {sorted(missing)}, '
                                 f'{len(overflow)} frames exceed a scanline limit')
        print(f"PASS: {len(sprite_audit)} frames cover ticks 1–1027 within H40 limits")
    switch_ticks = sorted(tick for tick in observed if 604 <= tick <= 616)
    print(f"PASS: observed switch ticks {switch_ticks[0]}–{switch_ticks[-1]}; "
          "cache and CRAM match after the switch")


if __name__ == '__main__':
    main()
