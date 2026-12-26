"""Read lossless GX RAM/VDP + raw RGB565 captured at the end of each frame."""
from freeze import *
def records(folder):
    last=None
    with (folder/'video.gxz').open('rb') as fp,(folder/'trace.csv').open() as log:
        for row in csv.DictReader(log):
            code=fp.read(4)
            data=np.frombuffer(zlib.decompress(fp.read(int.from_bytes(code,'little'))),'u1')
            if last is not None:data=data^last
            last=data
            assert len(data)==0x22550+224*256*2
            r={k:c if k in ('rising','buttons','flags','bolts','swords','sand') else int(c) for k,c in row.items()}
            yield r,data[:0x22550].tobytes(),data[0x22550:].view('<u2').reshape(224,256)
        assert not fp.read(1)
def rawrgb(m):
    return np.stack([((m>>s)&v)*255//v for s,v in [(11,31),(5,63),(0,31)]],axis=-1).astype('u1')
def planes(b,cam):
    def plane(t,off):
        m=np.frombuffer(vram(b,t,128),'>u2').reshape(32,64)[:28,np.arange(off//8,off//8+33)%64]
        assert not (m&0x1800).any()
        p=np.frombuffer(vram(b,0,640),'u1').reshape(640,8,4)[m&2047]
        i=np.stack([p>>4,p&15],axis=-1).reshape(28,33,8,8)
        c=np.array(cram(b))[i+((m>>9)&48)[:,:,None,None]]
        return np.where(i,c,-1).transpose(0,2,1,3).reshape(224,264)[:,off%8:off%8+256]
    a=plane(1536,cam)
    return np.maximum(0,np.where(a<0,plane(1792,cam//2),a))
if __name__=='__main__':
    folder=Path(sys.argv[1])
    prev=0
    for r,g,m in records(folder):
        n=r['n']; h,z=hscroll(g)
        if n%123==0 or r['hp']!=prev or r['ice'] and r['load'] in (1,2,16) and r['tick']==0 or r['timer']==1:
            sp=sprites(g)
            def count(cam):
                bg=planes(g,cam)
                return (rawrgb(m)!=rgb(np.where(sp<0,bg,sp))).any(2).sum()
            print(n,'x hp inv lives mana magic ice load tick',*[r[k] for k in 'x hp inv lives mana magic ice load tick'.split()],'cam',r['camera'],h,z,'err',count(-h),'sat',len(list(sat(g))),'boss',r['boss'],'ages',r['rising'],'shot',r['bolts'],'swords',r['swords'],flush=True)
        prev=r['hp']
