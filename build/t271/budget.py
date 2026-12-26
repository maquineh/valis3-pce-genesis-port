"""Cross-check native indices with the 61-color exporter. Never feed its new ordering to the disc."""
from poses import *
from subprocess import run
from checks import red
base=ROOT/'budget'
base.mkdir(exist_ok=True)
rows=[]
for v in REGIONS:
    for name,n in [('normal',10464),('damage',10914),('exclusive',10594)]:
        state=scene('desert',v,n)
        pal=np.array(cram(state))
        assert pal[0]==0 and (tuple(pal[32:48])==red)==(name=='damage')
        d=base/f'{v}-{name}'
        d.mkdir(exist_ok=True)
        groups=[set() for i in range(4)]
        for t,x in [(1536,160),(1792,80)]:
            m=np.frombuffer(vram(state,t,128),'>u2').reshape(32,64)[:28,np.arange(x,x+32)%64]
            for a in np.unique(m):groups[(a>>13)&3].add(int(a&2047))
        for f in range(75,85):
            if name!="damage" and (name=="normal")!=(f in registered):continue
            for *_,t,_ in descriptors(f,asset('phase4b2')):groups[2].update(range(t,t+4))
        for k in ['ring','desert','life','step10787','step10789','red']:
            for frame,r in trace(read(k,v)).items():
                if frame<10394 or frame>11121 or k=='ring' and frame>=10673 or k!='desert' and r.get('ice')=='0':continue
                if r['cram']!=','.join(f'{x:03X}' for x in pal):continue
                for x,y,w,h,l,t,f in json.loads(r['sat']):
                    if x+8*w<=0 or y+8*h<=0 or x>=256 or y>=224:continue
                    groups[l].update(range(t,t+w*h))
        sheets=[]
        for l,tiles in enumerate(groups):
            idx=np.zeros((8*((len(tiles)+31)//32),256),dtype='u1')
            for j,t in enumerate(sorted(tiles)):
                y,x=divmod(j,32)
                assert t<1472
                idx[8*y:8*y+8,8*x:8*x+8]=tile(state,t,1,1)
            words=pal[16*l+idx]
            col=np.stack([((words>>s&7)*255+3)//7 for s in (1,5,9)]+[255*(idx>0)],axis=2).astype('u1')
            path=d/f'line{l}.png'
            Image.fromarray(col).save(path)
            sheets.append(path)
            (d/f'line{l}.json').write_text(json.dumps(sorted(tiles)))
            rows.append([v,name,n,l,len(tiles),len(set(words[idx>0])),len(set(idx.flat)-{0})])
        out=d/'roundtrip'
        if not out.exists():
            run([sys.executable,'-B','.agents/skills/genesis-61-colors/scripts/genesis61.py',*sheets,'--out',out,'--backdrop','000000'],check=True,capture_output=True)
        meta=json.loads((out/'scene.json').read_text())
        assert meta['visible_budget']<=61
        assert not any(x&~0xeee for x in struct.unpack('>64H',(out/'cram.bin').read_bytes()))
        for l,p in enumerate(sheets):
            assert np.array_equal(np.array(Image.open(p)),np.array(Image.open(out/f'{l}-line{l}.png')))
        print(v,name,'union across tiles',meta['visible_budget'],'scene frame',n,'actual',trace(read('desert',v))[n]['colors'])
write('budget.csv','region palette frame line tiles distinctOpaque slots',rows)
