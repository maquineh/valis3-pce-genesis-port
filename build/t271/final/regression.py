"""Run the complete T270h comparison into a new directory, leaving every log intact."""
import os,sys,subprocess
from pathlib import Path
here=Path('build/t271/final')
dest=here/sys.argv[1]
assert dest.parent==here and dest.name.isidentifier()
dest.mkdir()
for src in here.glob('*.py'):
    text=src.read_text(encoding='utf8')
    if src.name=='probe.py':text=text.replace("OUT=ROOT/'final'",f"OUT=Path('{dest.as_posix()}')")
    if src.name=='disc.py':text=text.replace('build/t271/final/disc.csv',dest.as_posix()+'/disc.csv')
    (dest/src.name).write_text(text,encoding='utf8')
ps=(here/'allchecks.ps1').read_text().replace('build/t271/final/',dest.as_posix()+'/')
ps=ps.replace("('disc')","('disc','maps','check_maps')").replace("'desert','maps','check_maps','shared'","'desert','shared'")
(dest/'allchecks.ps1').write_text(ps)
os.environ['VALIS_REV']='t271f'
os.environ['PYTHONUTF8']='1'
subprocess.run(['pwsh','-NoProfile','-File',str(dest/'allchecks.ps1'),'t271f'],check=True)
for f in dest.glob('*.csv'):
    d=here/f.name
    if d.exists():
        assert d.read_bytes()==f.read_bytes(),f
    else:
        assert f.name in ['vram.csv','columns.csv','attributes.csv','vdp-entry.csv']
        d.write_bytes(f.read_bytes())
print('OK',dest)
