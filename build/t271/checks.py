"""Independent expectations for T271 CRAM and SAT."""
import json,struct
from pathlib import Path
rom=Path('Valis III (USA)/Valis III (USA).md').read_bytes()
norm=struct.unpack_from('>16H',rom,0x6988)
red=struct.unpack_from('>16H',rom,0x12e08)
attack={6:11,8:12,9:1,10:2,11:3,12:4,13:5,14:13,15:15}
variants=dict(zip([*range(368,384,4),*range(416,448,4)],(984,992,1004,1008,1012,1020,1028,1032,1036,1060,1080,1084)))
def body(s):return s[4]==2 and (976<=s[5]<1400 or s[5] in variants)
def original_parts(pieces):
    return [[x,y,w,h,l,variants.get(t,t) if l==2 else t,f] for x,y,w,h,l,t,f in pieces]

def shot(s):return 1400<=s[5]<1464 or 448<=s[5]<456
def base(s):return s[5] in (1464,1468,456,464,408,412)
def window(n):
    if not 10912<=n<11121:return False,False
    offset=(n-10912)%11
    return 2<=offset<8,offset in (2,4,6,8,10)
pce=struct.unpack_from('>16H',Path('build/t271/base/phase4b2.bin').read_bytes(),72)
slots=[0,6,7,8,9,10,11,14,12,1,2,3,4,5,13,15]
matched={976,1040,1088,1176,1232}
def palette(row):
    return tuple(int(x,16) for x in row['cram'].split(','))
def guard(old,cur,k,n):
    if k in ("life","ring") and n==dict(life=10541,ring=10673)[k]:
        assert old["sat"]==cur["sat"]
        return
    assert palette(old)==palette(cur) and old["sat"]==cur["sat"],(k,n)
