"""Track references and ISO root payloads, including modules outside the route."""
import csv, re, hashlib
from probe import FINAL
from pathlib import Path
base=Path('build/stg1a-rooftops-20261212')
def digest(b):return hashlib.sha256(b).hexdigest()
def files(b):
    pos=int.from_bytes(b[32926:32930],'little')*2048
    end=pos+int.from_bytes(b[32934:32938],'little')
    result={}
    while pos<end:
        size=b[pos]
        if not size:
            pos=(pos//2048+1)*2048
            continue
        if not b[pos+25]&2:
            start=int.from_bytes(b[pos+2:pos+6],'little')*2048
            length=int.from_bytes(b[pos+10:pos+14],'little')
            name=b[pos+33:pos+33+b[pos+32]].decode().split(';')[0]
            assert name not in result and start+length<=len(b)
            result[name]=digest(b[start:start+length])
        pos+=size
    return result
rows=[]
for v in ['NTSC','PAL']:
    prev=None
    for version in ('t270h',FINAL):
        d=base/f'{version}-{v}'
        cue=(d/'valis3.cue').read_text()
        refs=re.findall('FILE "([^"]+)"',cue)
        assert len(set(refs))==len(refs)==55 and all((d/f).is_file() for f in refs)
        assert cue==(base/f't263b-{v}/valis3.cue').read_text()
        iso=(d/'valis3.iso').read_bytes()
        rec=files(iso)
        assert len(rec)==52
        if prev:
            assert prev.keys()==rec.keys()
            changed=[k for k in rec if rec[k]!=prev[k]]
            print(v,version,changed)
            expected={'STAGE4B3.MMD'} if v=='PAL' else set()
            assert set(changed)==expected
        print(version,v,digest(iso))
        rows.append([v,version,'valis3.iso',digest(iso)])
        rows.extend([v,version,k,s] for k,s in rec.items())
        prev=rec
with open('build/t271/final/disc.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['region','version','file','sha256']);w.writerows(rows)
