"""T271. GX post-frame video, SAT links, CRAM and 68K work RAM (read-only)."""
import csv, sys, struct, ctypes as ct, zlib, json, hashlib
from pathlib import Path
sys.path[:0]=['tools','build/dep251']
import numpy as np
import test_megacd_libretro as gx
from capture_md_bosses import cram, CASES
ROOT=Path('build/t271')
OUT=ROOT/'final'
import os
FINAL=os.environ.get('VALIS_REV','t271f')
def png(path,video):
    """Same RGB565 expansion as gx.write_png, vectorized for full rooms."""
    from PIL import Image
    w,h,pitch,fmt,raw=video
    assert fmt==2
    value=np.ndarray((h,w),'<u2',raw,strides=(pitch,2))
    rgb=np.stack([((value>>s)&m)*255//m for s,m in [(11,31),(5,63),(0,31)]],axis=-1)
    Image.fromarray(rgb.astype('u1')).save(path,compress_level=1)

def sat(b):
    max_count=80 if b[0x22531]&1 else 64
    base=0x12425+((b[0x2252a]&(126 if max_count==80 else 127))<<9)
    seen=set()
    i=0
    while True:
        assert i<max_count and i not in seen, (i,seen)
        seen.add(i)
        y,l,a,x=struct.unpack_from('<4H',b,base+i*8)
        yield (x&511)-128,(y&511)-128,(l>>10&3)+1,(l>>8&3)+1,(a>>13)&3,a&2047,(a>>11)&3
        i=l&127
        if not i: break

def serialize(core):
    size=core.retro_serialize_size()
    buf=ct.create_string_buffer(size)
    assert core.retro_serialize(buf,size)
    return buf.raw[:0x22550]

def visible(video):
    w,h,pitch,fmt,raw=video
    assert fmt==2
    return int(np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel())))

def measure(b,video):
    width=320 if b[0x22531]&1 else 256
    counts=np.zeros((video[1],2),int)
    sprites=list(sat(b))
    for x,y,w,h,l,t,flip in sprites:
        assert t+w*h<=2048
        if y+h*8>0: counts[max(0,y):y+h*8]+=(1,w*8)
    ns,px=counts.max(0)
    return [visible(video),width,len(sprites),int(ns),int(px),int(b[0x22531]&8),','.join(f'{c:03X}' for c in cram(b)),json.dumps(sprites,separators=(',',':'))]

class Record:
    def __init__(self,d,columns):
        self.d=d
        d.mkdir(parents=True,exist_ok=True)
        self.out=(d/'trace.csv').open('x',newline='')
        self.w=csv.writer(self.out)
        self.w.writerow('frame colors width entries sprites pixels shadow cram sat'.split()+columns)
    def frame(self,core,n,video,row,save):
        b=serialize(core)
        vals=measure(b,video)
        self.w.writerow([n,*vals,*row])
        if save:
            png(self.d/f'{n}.png',video)
            (self.d/f'{n}.gx').write_bytes(zlib.compress(b,1))
        return vals
    def close(self):
        self.out.close()

def md(room,pal=False):
    import tempfile
    from pack_md_backgrounds import rooms
    rom=bytearray(Path('Valis III (USA)/Valis III (USA).md').read_bytes())
    assert hashlib.sha256(rom).hexdigest()=='6404ca8b868d3eaa8939a53ffc8a14e2c53dabdbf80fafcb23f99b5f3beca52a'
    start,end={25:(1100,2140),29:(750,3650),24:(960,3070),6:(5740,6320),26:(820,1520),28:(680,1250)}[room]
    desc=list(rooms(rom))[room][1]
    struct.pack_into('>5H',rom,0x56a,0x31fc,room,0xf414,0x601c,0x4e71)
    if room in (24,29,28):struct.pack_into('>H',rom,desc+8,{24:6,29:8,28:12}[room])
    if room==25:struct.pack_into('>H',rom,desc+4,224)
    if room==26:struct.pack_into('>HHHH',rom,desc+4,176,80,3,1)
    if pal: gx.CORE_OPTIONS['genesis_plus_gx_region_detect']='pal'
    rec=Record(ROOT/('MD-PAL' if pal else 'MD')/str(room),['actors'])
    clock=[]
    def keys(events,f,k):
        if k==3:
            dialogue=len(clock)>11 and clock[-11]==clock[-1]
            return (f<340 and f%40<3) or (f>500 and f%45<3 and dialogue)
        if room==25 and f>1050:return {6:f%320<150,7:f%320>=150,0:f%32<3,1:f%90<24}.get(k,False)
        return (k==7 and (f<1100 or f%400<200)) or (k==0 and f>820 and f%34<3)
    def before(engine,f):
        global core
        core=engine
    def after(n,video):
        if n<500:return
        ram=core.retro_get_memory_data(2)
        clock.append(ct.c_ubyte.from_address(ram+0xf4b3).value)
        if n<start:return
        assert ct.c_uint16.from_address(ram+0xf414).value==room
        a=np.frombuffer(ct.string_at(ram+0xe15a,206*16),'<i2').reshape(16,103)
        actors=[[i,*r[[6,8,10,7]].tolist()] for i,r in enumerate(a) if r[0]<0]
        k=CASES[room][2]
        rec.frame(core,n,video,[json.dumps(actors,separators=(',',':'))],True)
        if n==k and not pal:
            b=Path(f'build/md255/combat/{room}/{n}.bin').read_bytes()
            assert serialize(core)[0x12425:0x224a5]==b[0x12425:0x224a5]
    with tempfile.TemporaryDirectory(dir=rec.d) as tmp:
        cart=Path(tmp)/'start.md'
        cart.write_bytes(rom)
        sys.argv=['gx','--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll','--system','build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us','--cue',str(cart),'--output',str(rec.d),'--frames',str(end),'--script-only','--no-audio-file','--expect-video','pal' if pal else 'ntsc']
        gx.event_pressed=keys
        try: gx.main(before_frame=before,after_frame=after)
        finally: rec.close()
if __name__=='__main__':md(int(sys.argv[1]),'PAL' in sys.argv)


