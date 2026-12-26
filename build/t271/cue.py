from pathlib import Path
import re
import sys
for v in sys.argv[2:]:
 d=Path('build/stg1a-rooftops-20261212/'+sys.argv[1]+'-'+v)
 assert (d/"valis3.iso").is_file()
 s=Path('dist/valis3_mcd.cue').read_text().replace('"valis3_mcd.iso"','"valis3.iso"').replace('"valis3_mcd_track_', '"../../../dist/valis3_mcd_track_')
 files=re.findall('FILE "([^"]+)"',s)
 assert len(files)==55 and all((d/f).is_file() for f in files)
 print(len(files),[f for f in files if not (d/f).exists()][:3])
 (d/'valis3.cue').write_text(s)

