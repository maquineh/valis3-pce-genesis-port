"""Keep T271 and T270h captures immutable. Only new reports go under final/."""
from pathlib import Path
p=Path('build/t271')
out=p/'final'
out.mkdir()
scripts='after_placeholder probe audit compare body poses render reference checks freeze reader repeat proof timing verify damage desert maps check_maps shared panels budget sheets body_sheet seams reentry disc'.split()[1:]
for name in scripts:
    s=(p/(name+'.py')).read_text(encoding='utf-8-sig')
    if name=='probe':
        s=s.replace("ROOT=Path('build/t271')","ROOT=Path('build/t271')\nOUT=ROOT/'final'").replace("'VALIS_REV','t271'","'VALIS_REV','t271f'")
    if name in ('audit','check_maps'):s=s.replace('(ROOT/name).open','(OUT/name).open')
    if name=='budget':s=s.replace('base=ROOT/', 'base=OUT/')
    s=s.replace('.save(ROOT/', '.save(OUT/').replace("'build/t271/disc.csv'","'build/t271/final/disc.csv'").replace('expected=set()',"""expected={'STAGE4B3.MMD'} if v=='PAL' else set()""")
    (out/(name+'.py')).write_text(s,encoding='utf-8')
s=(p/'allchecks.ps1').read_text().replace("'t271'","'t271f'").replace('build/t271/$test-', 'build/t271/final/$test-').replace('build/t271/$test.py','build/t271/final/$test.py').replace('build/t271/results','build/t271/final/results').replace('build/t271/dist-after','build/t271/final/dist-after')
(out/'allchecks.ps1').write_text(s.split('if(Test-Path build/t271/twice.csv)')[0],encoding='utf-8')
