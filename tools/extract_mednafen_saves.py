"""Extract independent PCE snapshots and Mega Drive resources without replacing fixtures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from PIL import Image

from extract_sgdk_scenes import HEIGHT, STATE, WIDTH, background, sprites, pack_scene
from pce_stage_tables import compare_state
from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance as R, track2_source
from verify_sgdk_scenes import compare


ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    'baseram': ('MAIN', 'BaseRAM', 8192),
    'cdram': ('HuC', 'CDRAM', 65536),
    'vram': ('VDC', 'VRAM', 65536),
    'sat': ('VDC', 'SAT', 512),
    'cram': ('VCE', 'color_table', 1024),
    'mpr': ('CPU', 'MPR', 8),
}


def extract(path, disc, index01, fixtures, out):
    state = decompress(path)
    sections = parse_sections(state)
    raw = {}
    for key, (section, field, size) in FIELDS.items():
        data = sections[section][field][2]
        if len(data) != size:
            raise ValueError(f'{path}: unexpected {section}.{field} size')
        raw[key] = data
    label = R.STAGE_NAME_IN_CDRAM
    stage = raw['cdram'][label:label+5].decode('ascii')
    if stage not in R.STAGE_SECTORS:
        raise ValueError(f'{path}: no known stage in CDRAM')
    block = R.read_stage(disc, stage, index01)
    check = compare_state(block, path, sections)
    digest = check['sha256']
    # Slot names are reused by Mednafen. Keep captures with different content separate.
    folder = out / f'{stage}-{path.suffix[1:]}-{digest[:12]}'
    vdc = sections['VDC']
    regs = {key: int.from_bytes(vdc[key][2], 'little')
            for key in ('BXR', 'BYR', 'MWR', 'HDR', 'CR', 'BG_XOffset', 'BG_YOffset')}
    if regs['MWR'] & 0x7c != 0x50 or regs['HDR'] & 0x7f != 31:
        raise ValueError(f'{path}: unsupported screen geometry')
    raw['bat'] = raw['vram'][:0x2000]
    # Keep the actual VCE colors even during a fade or a palette effect.
    colors = [c & 0x1ff for c in struct.unpack('<512H', raw['cram'])]
    bg = background(raw['vram'], colors, regs['BXR'], regs['BYR'] + 1)
    objects = sprites(raw['sat'], raw['vram'], colors) if regs['CR'] & 0x40 else []
    packed, changed = pack_scene(bg, objects, colors[0])
    exact = sum(block[R.TILES+i:R.TILES+i+32] == raw['vram'][0x2000+i:0x2020+i]
                for i in range(0, 1024*32, 32))
    width, height = struct.unpack_from('<II', state, 24)
    folder.mkdir(parents=True, exist_ok=True)
    if width and height:
        Image.frombytes('RGB', (width, height), state[32:32+width*height*3]).save(folder/'preview.png')
    blobs = {**raw, **{'md_'+key: data for key, data in packed.items()}}
    for key, data in blobs.items():
        (folder / (key+'.bin')).write_bytes(data)
    pc = int.from_bytes(sections['CPU']['PC'][2], 'little')
    info = dict(check, stage=stage, sector=R.STAGE_SECTORS[stage],
                stage_sha256=sha256(block).hexdigest(), folder=folder.name,
                matching_fixtures=fixtures.get(digest, []), pc=pc,
                mpr=list(raw['mpr']), pc_bank=raw['mpr'][pc >> 13], vdc=regs,
                vram_exact_first_1024=exact, palette_source='VCE.color_table',
                md_tiles=len(packed['tiles'])//32, md_sat_entries=len(objects),
                palette_substituted_samples=changed)
    scene = dict(source=str(path.resolve()), stage=stage, screen_cols=WIDTH//8,
                 screen_rows=HEIGHT//8, screens=1, tiles=info['md_tiles'],
                 bg_origin=[regs['BXR'], regs['BYR']+1], sat_entries=[obj for obj, _ in objects],
                 palette_source=info['palette_source'], palette_substituted_samples=changed)
    (folder/'md.json').write_text(json.dumps(scene, indent=2)+'\n', encoding='utf8')
    if (width, height) == (288, 232):
        result = compare(folder, 'md')
        result.pop('stage')
        info['preview_comparison'] = result
    details = dict(info,
                   sha256_files={key+'.bin': sha256(data).hexdigest() for key, data in blobs.items()})
    (folder/'capture.json').write_text(json.dumps(details, indent=2)+'\n', encoding='utf8')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mcs', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT/'build/pce_parity/mednafen')
    args = parser.parse_args()
    paths = sorted(args.mcs.glob(STATE+'.mc[0-9]'))
    if not paths:
        parser.error('no Valis III states in the specified directory')
    fixtures = {}
    for directory in (ROOT, ROOT/'states'):
        for file in sorted(directory.glob('*.mc[0-9]')):
            fixtures.setdefault(sha256(file.read_bytes()).hexdigest(), []).append(
                file.relative_to(ROOT).as_posix())
    source, index01 = track2_source(ROOT)
    captures = []
    with source.open('rb') as disc:
        for path in paths:
            info = extract(path, disc, index01, fixtures, args.out)
            captures.append(info)
            print(info['folder'], info['matched_bat_words'], 'BAT words,',
                  info['md_tiles'], 'tiles,', info['md_sat_entries'], 'sprite entries,',
                  info['palette_substituted_samples'], 'color substitutions')
    manifest = dict(source=source.name, track=2, index01=index01, captures=captures,
                    total_matched_bat_words=sum(c['matched_bat_words'] for c in captures))
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf8')
    print('Verified', manifest['total_matched_bat_words'], 'BAT words')


if __name__ == '__main__':
    main()
