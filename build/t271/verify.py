"""Check both plane images, per-blank upload, 128 KiB banks and MD hit variant."""
from compare import *
from rom_provenance import RomProvenance as P

data=asset('phase4b2')
assert data==(ROOT/"base"/'phase4b2.bin').read_bytes()
assert (ROOT/'base/phase4b2.bin').read_bytes()==Path('build/t269/phase4b2.bin').read_bytes()
old=Path('build/t266/phase4b2-t263b.bin').read_bytes()
assert len(old)==len(data)==77850
assert all((Path('build/t266')/f'{k}-t263b.bin').read_bytes()==asset(k) for k in ('glames','iceboss'))
def hexdigest(b):return hashlib.sha256(b).hexdigest()
toc=json.loads(Path('build/extracted/tracks.json').read_text())
track=Path('build/extracted/data/track_02.bin')
assert toc['tracks'][1]['index01']==225 and track.stat().st_size==2352*toc['tracks'][1]['frames']
with track.open('rb') as fp:
    src=P.read_stage(fp,'STG4B')
    assert hexdigest(src)=='1a902e9a968bf45abfbbef3fc487707ba9d6e595aadf4b36ebfa9876952edc02'
    write('source.csv','stage sectorSplit sectorTrack sha256',[['STG4B',P.STAGE_SECTORS['STG4B'],P.STAGE_SECTORS['STG4B']+225,hexdigest(src)]])

def screen(b,alt):
    # Compose A over B, checking every cell on the locked arena screen.
    cells=np.frombuffer(b,'>u2',304*28,136+640*32).reshape(304,28)
    tiles=np.frombuffer(b,'u1',448*32,136).reshape(448,32)
    pal=np.frombuffer(b,'>u2',64,8).astype(int)
    top=cells[160:192].T
    rear=cells[-32:].T.copy()
    if alt:
        rear[9:12]=np.frombuffer(b,'>u2',96,136+400*32).reshape(3,32)
        pal[:32]=np.frombuffer(b,'>u2',32,136+406*32)
    def plane(m):
        assert not (m&0x1800).any()
        u=tiles[m&2047]
        i=np.stack((u>>4,u&15),axis=-1).reshape(28,32,8,8)
        colors=pal[((m>>13)&3)[:,:,None,None]*16+i]
        return np.where(i,colors,-1).transpose(0,2,1,3).reshape(224,256)
    f=plane(top)
    return np.where(f>=0,f,plane(rear))
assert np.array_equal(screen(old,False),screen(data,True))
print('Locked planes',256*224,'pixels, no color or transparency changes')

def symbol(region,module,name):
    path=Path(f'build/stg1a-rooftops-20261212/{FINAL}-{region}/build/{module}.mmd.elf.sym')
    return next(int(s.split()[0],16) for s in path.read_text().splitlines() if s.endswith(' '+name))
uploads=[]
for v in REGIONS:
    pos=symbol(v,'stage4b3','phase4_room')+len(data)-16640
    art=data[-16640:]
    def check(label,n,dst,source,size):
        assert (source>>17)==((source+size-1)>>17)
        assert dst%32==0 and size%2==0
        uploads.append([v,label,n,f'{dst:04X}',f'{source:06X}',size])
    check('guard',10378,448*32,pos,768)
    for i in range(16):
        n=10378+i
        b=scene('desert',v,n)
        check('guard',n,(976+31*i)*32,pos+768+i*992,992)
        for t,count in [(368,16),(416,32)]:
            assert vram(b,t,count)==data[136+t*32:136+(t+count)*32]
        assert vram(b,448,24)==art[:768]
        assert vram(b,976,31*(i+1))==art[768:768+(i+1)*992]
        assert ((b[0x2252a]&127)<<9)==1472*32==0xb800
    pos=symbol(v,'gallery','glames')+3110
    check('glames','',816*32,pos,144*32)
    src=pos+144*32
    split=0x20000-(src&0x1ffff)
    assert 0<split<368*32
    check('glames','',976*32,src,split)
    # The second segment can start on a word within a tile.
    dst=976*32+split
    assert ((src+split)&0x1ffff)==0 and (dst+368*32-split)==1344*32
    uploads.append([v,'glames','',f'{dst:04X}',f'{src+split:06X}',368*32-split])
    print(v,'guard 16 DMA steps verified, Glames',split,368*32-split)
write('dma.csv','region boss frame vramHex sourceHex bytes',uploads)

md=trace(ROOT/'MD/28')
oldmd=trace(Path('build/t270/MD/28'))
assert {n:md[n] for n in oldmd}==oldmd
for p in Path('build/t270/MD/28').glob('*.gx'):
    assert load(p)==load(ROOT/'MD/28'/p.name)
print('NTSC cart repeat:',len(oldmd),'matching rows')
assert len(oldmd)==570
palmd=Path('build/t270/MD-PAL/28')
assert trace(palmd)==trace(ROOT/'MD-PAL/28')
for p in palmd.glob('*.gx'):
    assert load(p)==load(ROOT/'MD-PAL/28'/p.name)
print('PAL cart repeat:',len(trace(palmd)),'matching rows')
# Reserved terrain copies under the sand palette. Prove the normal and red planes match.
for v in REGIONS:
    b=scene('desert',v,10914)
    c=scene('desert',v,10911)
    test=bytearray(data)
    struct.pack_into('>32H',test,136+406*32,*cram(b)[:32])
    assert np.array_equal(screen(data,True),screen(test,True))
    assert any(data[136+408*32:136+416*32])
    for i,j in [(408,1464),(412,1468)]:
        assert np.array_equal(colors(tile(b,i),b,1),colors(tile(c,j),scene('desert',v,10397),2))
        assert set(np.unique(tile(b,i)))=={0,13,14,15}
    print(v,'both palettes, locked planes and hot base colors OK')

for v in REGIONS:
    def symbols(rev):
        p=Path(f'build/stg1a-rooftops-20261212/{rev}-{v}/build/stage4b3.mmd.elf.sym')
        return {s[2]:s[0] for l in p.read_text().splitlines() if len(s:=l.split())==3 and s[1] in ('B','b')}
    a,b=map(symbols,['t270h',FINAL])
    assert a==b,(v,set(a.items())^set(b.items()))
    print(v,len(b),'BSS addresses match')
