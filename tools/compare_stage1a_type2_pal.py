"""Compare each visible PAL Type 2 frame with its PCE source update."""

import argparse
import csv
import ctypes as ct
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import test_megacd_libretro as harness
from test_campaign_pickups import symbols
from test_stage1a_pal_handoff import BRAM, STG1A, latest_checkpoint
from test_title_menu_integration import checkpoint_crc_offset, crc16_ccitt


FIRST_TYPE2_UPDATE = 141
FIRST_PATH_LENGTH = 576
PCE_TYPE2_Y_OFFSET = 512
STAGE1A_TYPE2_TILE_BASE = 1280


def cue_disc_hash(cue):
    text = cue.read_text()
    match = re.search(r'^FILE "([^"]+)" BINARY$', text, re.MULTILINE)
    if not match:
        raise ValueError(f"missing first data track in {cue}")
    disc = (cue.parent / match.group(1)).resolve()
    return hashlib.sha256(disc.read_bytes()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('core', 'system', 'cue', 'artifacts', 'bram',
                 'source-trace', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--frames', type=int, default=3200)
    parser.add_argument('--right-start', type=int, default=2480)
    parser.add_argument('--right-frames', type=int, default=118)
    parser.add_argument('--left-frames', type=int, default=33)
    args = parser.parse_args()

    args.output.mkdir(parents=True)
    image_dir = args.output / 'frames'
    image_dir.mkdir()
    save_dir = args.output / 'save'
    save_dir.mkdir()

    kernel = symbols(args.artifacts / 'build', 'ipx')
    stage1a = symbols(args.artifacts / 'build', 'stage1a')
    actor_offset = stage1a['stage1a_type2']
    inventory_offset = kernel['campaign_items']
    scene_offset = kernel['next_module']

    fixture = bytearray(args.bram.read_bytes())
    checkpoint = latest_checkpoint(fixture)
    struct.pack_into('>BBHH', fixture, checkpoint + 4,
                     STG1A, 1, 0x9820, 208)
    crc_offset = checkpoint + checkpoint_crc_offset(3)
    struct.pack_into('>H', fixture, crc_offset,
                     crc16_ccitt(fixture[checkpoint:crc_offset]))
    (save_dir / BRAM).write_bytes(fixture)

    pce = json.loads(args.source_trace.read_text())
    pce_frames = {frame['source_update']: frame for frame in pce['frames']}
    samples = []
    current_core = {'instance': None}

    def before_frame(core, frame_number):
        current_core['instance'] = core

    def after_frame(frame_number, video):
        core = current_core['instance']
        address = core.retro_get_memory_data(2)
        ram_size = core.retro_get_memory_size(2)
        if not address or ram_size < 65536:
            raise RuntimeError('libretro did not expose 68000 work RAM')
        ram = (ct.c_ubyte * 65536).from_address(address)
        if ram[scene_offset ^ 1] != STG1A:
            return

        x_q4, y_q4, trace_index = struct.unpack_from('<hhH', ram,
                                                     actor_offset)
        active, frame_index, contact, hp, hit_timer, player_hit_timer, started = (
            ram[(actor_offset + i) ^ 1] for i in range(6, 13))
        if not started or not active or trace_index >= FIRST_PATH_LENGTH:
            return

        if not hasattr(core, '_type2_serialized_size'):
            core.retro_serialize_size.restype = ct.c_size_t
            core.retro_serialize.argtypes = [ct.c_void_p, ct.c_size_t]
            core.retro_serialize.restype = ct.c_bool
            core._type2_serialized_size = core.retro_serialize_size()
        state = ct.create_string_buffer(core._type2_serialized_size)
        if not core.retro_serialize(state, core._type2_serialized_size):
            raise RuntimeError('libretro could not serialize VDP state')

        snapshot = state.raw
        vdp = 16 + 0x10000 + 0x2000 + 1 + 4 + 0x10
        sat_offset = vdp
        vram_offset = vdp + 0x400
        registers_offset = vram_offset + 0x10000 + 0x80 + 0x80
        registers = snapshot[registers_offset:registers_offset + 0x20]
        hscroll_offset = vram_offset + ((registers[13] & 0x3F) << 10)
        hscroll_bytes = snapshot[hscroll_offset:hscroll_offset + 2]
        # Genesis Plus GX serializes the VDP's internal uint16 storage in host
        # byte order; on this core, VRAM words are little-endian in the state.
        hscroll = struct.unpack('<h', hscroll_bytes)[0]
        vdp_scroll_x = -hscroll

        # Genesis Plus GX saves the VDP sprite attribute table first in its
        # VDP block. Read the rendered coordinates as an independent check on
        # the camera and the actor-position calculations above.
        player_sat_x = struct.unpack_from('<H', snapshot, sat_offset + 6)[0]
        player_screen_x = player_sat_x - 128 + 8
        type2_sat_x = None
        for slot in range(80):
            entry = sat_offset + slot * 8
            tile = struct.unpack_from('<H', snapshot, entry + 4)[0] & 0x07FF
            if STAGE1A_TYPE2_TILE_BASE <= tile < STAGE1A_TYPE2_TILE_BASE + 164:
                type2_sat_x = struct.unpack_from('<H', snapshot, entry + 6)[0] - 128
                break

        source_update = FIRST_TYPE2_UPDATE + trace_index
        source = pce_frames[source_update]
        actor = next((entry for entry in source['active_actors']
                      if entry['type'] == 2), None)
        if actor is None:
            raise RuntimeError(f'PCE Type 2 absent at source update {source_update}')

        pce_x = actor['x_12_4_raw'] / 16
        pce_y = actor['y_12_4_raw'] / 16 - PCE_TYPE2_Y_OFFSET
        pce_camera = source['camera_position_12_4_raw'][0] / 16
        pce_player_x = source['player_x_12_4_raw'] / 16
        pce_type2_left = pce_x - 16 - pce_camera
        md_camera_x = (None if type2_sat_x is None else
                       x_q4 / 16 - 16 - type2_sat_x)
        row = {
            'pal_frame': frame_number,
            'source_update': source_update,
            'trace_index': trace_index,
            'pce_x': pce_x,
            'md_x': x_q4 / 16,
            'delta_x': x_q4 / 16 - pce_x,
            'pce_y_screen': pce_y,
            'md_y_screen': y_q4 / 16,
            'delta_y_screen': y_q4 / 16 - pce_y,
            'pce_camera_x': pce_camera,
            'md_camera_from_type2_x': md_camera_x,
            'delta_camera_x': (None if md_camera_x is None else
                               md_camera_x - pce_camera),
            'md_vdp_scroll_x': vdp_scroll_x,
            'delta_vdp_scroll_x': vdp_scroll_x - pce_camera,
            'hscroll_vram_bytes': hscroll_bytes.hex().upper(),
            'pce_player_x': pce_player_x,
            'pce_player_screen_x': pce_player_x - pce_camera,
            'md_player_screen_x': player_screen_x,
            'delta_player_screen_x': player_screen_x -
                                     (pce_player_x - pce_camera),
            'md_player_world_x': player_screen_x + vdp_scroll_x,
            'delta_player_world_x': player_screen_x + vdp_scroll_x -
                                    pce_player_x,
            'pce_type2_left': pce_type2_left,
            'md_type2_left': type2_sat_x,
            'delta_type2_left': (None if type2_sat_x is None else
                                 type2_sat_x - pce_type2_left),
            'pce_frame': actor['frame'],
            'md_frame': 75 + frame_index,
            'pose_match': frame_index == actor['frame'] - 75,
            'enemy_hp': hp,
            'enemy_hit_timer': hit_timer,
            'player_hit_timer': player_hit_timer,
            'scroll_registers': '%02X/%02X' % (registers[1], registers[12]),
        }
        samples.append(row)
        if video:
            harness.write_png(image_dir / f'pal_{frame_number:04d}.png', video)

    right_end = args.right_start + args.right_frames
    left_start = right_end
    events = [
        '600:start:4', '2230:down:4', '2270:start:4',
        f'{args.right_start}:right:{args.right_frames}',
        f'{left_start}:left:{args.left_frames}',
    ]
    sys.argv = [
        sys.argv[0], '--core', str(args.core), '--system', str(args.system),
        '--cue', str(args.cue), '--output', str(args.output / 'run'),
        '--save-dir', str(save_dir), '--frames', str(args.frames),
        '--script-only', '--no-audio-file', '--expect-video', 'pal',
    ]
    for event in events:
        sys.argv += ['--event', event]

    harness.CORE_OPTIONS['genesis_plus_gx_overscan'] = 'disabled'
    harness.main(before_frame=before_frame, after_frame=after_frame)

    if not samples:
        raise RuntimeError('Type 2 did not become active in the PAL capture')
    csv_path = args.output / 'comparison.csv'
    with csv_path.open('w', newline='', encoding='utf-8') as output:
        writer = csv.DictWriter(output, fieldnames=list(samples[0]))
        writer.writeheader()
        writer.writerows(samples)

    exact_xy = sum(row['delta_x'] == 0 and row['delta_y_screen'] == 0
                   for row in samples)
    inferred_camera_samples = [row for row in samples
                               if row['delta_camera_x'] is not None]
    actor_screen_samples = [row for row in samples
                            if row['delta_type2_left'] is not None]
    player_screen_samples = samples
    report = {
        'cue': str(args.cue),
        'disc_sha256': cue_disc_hash(args.cue),
        'core': str(args.core),
        'core_sha256': file_hash(args.core),
        'pce_source_trace': str(args.source_trace),
        'pce_route': pce['route'],
        'pal_input_events': events,
        'pal_frames': args.frames,
        'sampled_pal_frames': len(samples),
        'first_pal_frame': samples[0]['pal_frame'],
        'last_pal_frame': samples[-1]['pal_frame'],
        'first_source_update': samples[0]['source_update'],
        'last_source_update': samples[-1]['source_update'],
        'actor_xy_exact_frames': exact_xy,
        'type2_visible_frames': len(actor_screen_samples),
        'type2_offscreen_frames': len(samples) - len(actor_screen_samples),
        'camera_exact_frames': sum(row['delta_vdp_scroll_x'] == 0
                                   for row in samples),
        'actor_screen_x_exact_frames': sum(row['delta_type2_left'] == 0
                                           for row in actor_screen_samples),
        'player_screen_x_exact_frames': sum(
            row['delta_player_screen_x'] == 0 for row in player_screen_samples),
        'vdp_scroll_exact_frames': sum(row['md_vdp_scroll_x'] ==
                                       row['pce_camera_x'] for row in samples),
        'max_abs_camera_dx': max(abs(row['delta_vdp_scroll_x'])
                                 for row in samples),
        'max_abs_sprite_inferred_camera_dx': max(
            (abs(row['delta_camera_x']) for row in inferred_camera_samples),
            default=None),
        'pose_exact_frames': sum(row['pose_match'] for row in samples),
        'max_abs_actor_dx': max(abs(row['delta_x']) for row in samples),
        'max_abs_actor_dy_screen': max(abs(row['delta_y_screen'])
                                       for row in samples),
        'max_abs_actor_screen_dx': max(
            (abs(row['delta_type2_left']) for row in actor_screen_samples),
            default=None),
        'max_abs_player_screen_dx': max(
            abs(row['delta_player_screen_x']) for row in player_screen_samples),
        'max_abs_player_world_dx': max(
            abs(row['delta_player_world_x']) for row in player_screen_samples),
        'sampled_hscroll_values': sorted({row['hscroll_vram_bytes']
                                          for row in samples}),
        'comparison_csv': str(csv_path),
        'pal_frames_png_dir': str(image_dir),
    }
    (args.output / 'report.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
