"""Byte-exact state comparison, with attribution of each changed 68k word or Z80 byte."""
from reader import *
from collections import Counter
def symbols(rev,v):
    f=Path(f'build/stg1a-rooftops-20261212/{rev}-{v}/build/stage4b3.mmd.elf.sym')
    return {a[2]:int(a[0],16) for l in f.read_text().splitlines() if len(a:=l.split())==3}
def word(g,x):
    return struct.unpack_from('<H',g,16+(x&65535))[0]
def long(g,x):
    return (word(g,x)<<16)|word(g,x+2)
class StateCheck:
    def __init__(self,v,k,rev):
        self.v=v
        self.k=k
        self.s=s=symbols(rev,v)
        a=symbols('t270h',v)
        assert {z:x for z,x in s.items() if x>=0xff0000}=={z:x for z,x in a.items() if x>=0xff0000}
        self.src=s['phase4_room']
        self.deltas={}
        self.rows=[]
        self.counts=Counter()
        self.marks=[]
        assert (s['guard_load'],s['guard_palette'],s['ice_art'],s['rising'],s['site_count'])==(0xffc01a,0xffc032,0xffc02a,0xffc006,0xffc074)
        assert self.src==(0x20859c if v=='NTSC' else 0x208568)
        if v=='PAL':
            bios=Path('build/campaign-save-pal-20261203/system/bios_CD_E.bin').read_bytes()
            assert bios[0xda6:0xda8].hex()=='6018' and bios[0xdc0:0xdca].hex()=='33f8fdb600c000044e75'
    def compare(self,b,g,n,locked):
        v,k=self.v,self.k
        def delta(name,addr,p,q):
            self.counts[name]+=1
            key=name,addr,p,q
            t=self.deltas.setdefault(key,[n,n,0]);t[1]=n;t[2]+=1
        assert g[:16]==b[:16] and b[0x12010:0x12425]==g[0x12010:0x12425],(v,k,n,'internal')
        # Timestamp checked independently by repeat.py against each ISO.
        m=0
        if b[16:0x7ea0]!=g[16:0x7ea0] or b[0x7ef0:0x10010]!=g[0x7ef0:0x10010]:
            assert v=='PAL' and b[16:0x7ea0]==g[16:0x7ea0] and b[0x7ef0:0xfc10]==g[0x7ef0:0xfc10] and b[0xfd10:0x10010]==g[0xfd10:0x10010],(k,n,'RAM')
            for i in np.flatnonzero(np.frombuffer(b,'<u2',128,0xfc10)!=np.frombuffer(g,'<u2',128,0xfc10)):
                addr=0xfc00+int(i)*2
                p,q=word(b,addr),word(g,addr)
                if n==9597 and addr in (0xfc96,0xfc9a):
                    assert word(b,0xfc96)==0x2014 and word(g,0xfc96)==0x2018
                    assert long(b,0xfc98)==0xda6 and long(g,0xfc98)==0xdc8
                    tag='BIOS.SR' if addr==0xfc96 else 'BIOS.PC'
                else:
                    assert word(b,addr-2)==word(g,addr-2)==0x20 and ((0x544<=p<0xfd0 and q==p-14) or (0x159e<=p<0x6388 and q==p+2)),(v,k,n,hex(addr),hex(p),hex(q))
                    tag='68K.stack'
                delta(tag,0xff0000+addr,p,q)
                m+=1
        z=0
        x,y=b[0x10010:0x12010],g[0x10010:0x12010]
        if x!=y:
            assert v=='PAL' and x[0x75e:0x763].hex()=='ed5f32171c' and x[0x38:0x3c].hex()=='f5c5d5e5' and x[0x52:0x55].hex()=='31fd1f'
            for i in np.flatnonzero(np.frombuffer(x,'u1')!=np.frombuffer(y,'u1')):
                addr=int(i)
                assert addr==0x1c17 or 0x1fec<=addr<=0x1ff9,(v,k,n,hex(addr))
                delta('Z80.R' if addr==0x1c17 else 'Z80.stack',addr,x[addr],y[addr])
                z+=1
        self.rows.append([v,k,n,m,z])
        s=self.s
        assert [word(g,s[t]) for t in ('width','sector','room','site_count')]==[1536,584,2,5]
        pointers=[long(g,s[t]) for t in ('front','rear','heights','parts','sites')]
        assert pointers==[self.src+off for off in [20616,31368,37640,57036,58668]]
        if locked:assert long(g,s['ice_art'])==self.src+58702
    def dump(self,out):
        with (out/'states.csv').open('x',newline='') as fp:
            w=csv.writer(fp);w.writerow('region route frame words68k bytesZ80'.split())
            w.writerows(self.rows)
        with (out/'memory.csv').open('x',newline='') as fp:
            w=csv.writer(fp);w.writerow('region route source address before after first last samples'.split())
            for (tag,addr,p,q),vals in sorted(self.deltas.items()):w.writerow([self.v,self.k,tag,f'{addr:06X}',f'{p:04X}',f'{q:04X}',*vals])
        return self.counts
