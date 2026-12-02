"""Extract stage 1A placements and the frame selected by the retail initializer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from pce_stage_tables import frame_records
from rom_provenance import RomProvenance as R, track2_source


def placements(block):
    frames = frame_records(block)['stage_offsets']
    actors, secondary = [], []
    for i in range(4, 92):
        x, y = block[R.PLACEMENT_X+i], block[R.PLACEMENT_Y+i]
        # Both retail scanners exclude 0xff at their saturated upper bounds.
        if 255 in (x, y):
            continue
        flags = block[R.PLACEMENT_FLAGS+i]
        if i >= 60:
            secondary.append(dict(record=i, x=x, y=y, value=flags))
            continue
        template = flags & 15
        offset = R.ACTOR_TEMPLATES + 19 * template
        tpl = block[offset:offset+19]
        seq = tpl[2]
        ptr, = unpack_from('<H', block, R.ANIMATION_POINTERS + 2 * seq)
        anim = ptr - R.CPU_STAGE_BASE
        count = block[anim]
        duration, frame = block[anim+2*count-1:anim+2*count+1]
        actors.append(dict(record=i, x=x, y=y, flags=flags, template=template,
                           handler=tpl[1], sequence=seq, frame=frame, palette=tpl[3],
                           duration=duration, template_offset=offset, animation_offset=anim,
                           frame_offset=frames[frame], initial_actor_flags=tpl[0]))
    return actors, secondary


def c_data(actors, secondary, regions):
    def table(ctype, name, entries, fields):
        rows = ['    {' + ', '.join(str(row[k]) for k in fields) + '},' for row in entries]
        return '\n'.join([f'static const {ctype} {name}[] = {{', *rows, '};'])

    return ('/* Generated from TJCD0009 by tools/pce_stage_events.py. */\n'
            + table('Stage1aRegion', 'stage1a_regions', regions,
                    ('min_x', 'min_y', 'max_x', 'max_y', 'start_x', 'start_y', 'exit_x', 'exit_y'))
            + '\n\n'
            + table('Stage1aPlacement', 'stage1a_placements', actors,
                    ('record', 'x', 'y', 'flags', 'handler', 'sequence', 'frame', 'palette', 'duration'))
            + '\n\n' + table('Stage1aPropPlacement', 'stage1a_prop_placements', secondary,
                            ('record', 'x', 'y', 'value')) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-header', action='store_true',
                        help='update the checked-in native stage 1A placement table')
    args = parser.parse_args()
    path, index = track2_source(Path('.'))
    with path.open('rb') as media:
        block = R.read_stage(media, 'STG1A', index)
    actors, secondary = placements(block)
    names = ('min_x', 'min_y', 'max_x', 'max_y', 'start_x', 'start_y', 'exit_x', 'exit_y')
    regions = [dict(zip(names,block[0x14+i*8:0x1c+i*8])) for i in range(block[0x11]+1)]
    generated = c_data(actors, secondary, regions)
    header = Path('game/src/stage1a_event_data.h')
    if args.write_header:
        header.write_text(generated, encoding='ascii')
    elif header.read_text(encoding='ascii') != generated:
        raise ValueError('stage1a_event_data.h differs from the disc extraction')
    report = dict(source=str(path), track=2, index01=index, stage_sector=R.STAGE_SECTORS['STG1A'],
                  stage_sha256=sha256(block).hexdigest(), stage_bank=0x85,
                  regions=regions, actors=actors, secondary=secondary)
    dest = Path('build/pce_parity/stg1a-events.json')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'STG1A has {len(actors)} regular and {len(secondary)} secondary placements; {header} matches.')


if __name__ == '__main__':
    main()
