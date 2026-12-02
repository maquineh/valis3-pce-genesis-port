"""Recover complete character graphics banks corroborated by 16 KiB of live VRAM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from pce_state import decompress, parse_sections
from rom_provenance import RomProvenance as R, track2_payload


def extract(root, out):
    track = track2_payload(root)
    states = sorted([*root.glob('*.mc?'), *(root/'states').glob('*.mc?')])
    out.mkdir(parents=True, exist_ok=True)
    banks = {}
    unmatched = []
    for state in states:
        section = parse_sections(decompress(state))['VDC']
        vram = section['VRAM'][2]
        bank = vram[R.PLAYER_VRAM_START:R.PLAYER_VRAM_START+R.PLAYER_BANK_BYTES]
        source = state.relative_to(root).as_posix()
        digest = sha256(bank).hexdigest()
        if digest in banks:
            banks[digest]['states'].append(source)
            continue
        offsets = []
        pos = track.find(bank)
        while pos >= 0:
            offsets.append(pos)
            pos = track.find(bank, pos+1)
        if not offsets:
            unmatched.append(source)
            continue
        filename = f'track2_{offsets[0]:06x}.pce4bpp'
        (out/filename).write_bytes(track[offsets[0]:offsets[0]+R.PLAYER_BANK_BYTES])
        banks[digest] = {'file': filename, 'sha256': digest, 'track2_user_offsets': offsets,
                         'states': [source]}
    info = {'vram_byte': R.PLAYER_VRAM_START, 'bank_bytes': R.PLAYER_BANK_BYTES,
            'patterns_per_bank': R.PLAYER_BANK_BYTES//128,
            'banks': list(banks.values()), 'states_without_full_bank_match': unmatched}
    (out/'manifest.json').write_text(json.dumps(info, indent=2)+'\n', encoding='utf-8')
    return info


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=root/'build/character_banks')
    result = extract(root, parser.parse_args().out)
    print(f'{len(result["banks"])} complete graphics banks; {len(result["states_without_full_bank_match"])} partial/unmatched captures')
