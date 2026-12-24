"""Check the save importer against the project's original STG4A capture."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from extract_mednafen_saves import ROOT, STATE, extract, track2_source
from pack_stage_actor_frames import OUT, STAGES, generate
from pce_state import decompress, parse_sections


class SaveTest(unittest.TestCase):
    def test_graveyard_capture(self):
        source, index01 = track2_source(ROOT)
        save = ROOT / 'states' / (STATE + '.mc9')
        digest = hashlib.sha256(save.read_bytes()).hexdigest()
        fixture = save.relative_to(ROOT).as_posix()
        with TemporaryDirectory() as tmp, source.open('rb') as disc:
            info = extract(save, disc, index01, {digest: [fixture]}, Path(tmp))
            self.assertEqual(info['stage'], 'STG4A')
            self.assertEqual(info['matching_fixtures'], [fixture])
            self.assertEqual(info['matched_bat_words'], 1088)
            self.assertEqual(info['vram_exact_first_1024'], 1024)
            folder = Path(tmp) / info['folder']
            sections = parse_sections(decompress(save))
            self.assertEqual((folder/'cram.bin').read_bytes(), sections['VCE']['color_table'][2])
            self.assertEqual((folder/'bat.bin').read_bytes(), sections['VDC']['VRAM'][2][:8192])
            self.assertEqual((folder/'md_maps.bin').stat().st_size, 32 * 23 * 2)
            self.assertEqual((folder/'md_pal.bin').stat().st_size, 128)
            details = json.loads((folder/'capture.json').read_text())
            for name, expected in details['sha256_files'].items():
                self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(), expected)
        self.assertEqual(hashlib.sha256(save.read_bytes()).hexdigest(), digest)

    def test_campaign_player_and_palette(self):
        stage = next(s for s in STAGES if s[1] == b'STG4A')
        for name, expected in generate(*stage).items():
            self.assertEqual((OUT/name).read_bytes(), expected, name)


if __name__ == '__main__':
    unittest.main()
