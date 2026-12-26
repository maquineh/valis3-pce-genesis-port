"""Check all sky tiles and the full, unoccluded pieces including rising tops."""
from reference import *
a=(ROOT/'base/phase4b2.bin').read_bytes()
b=asset('phase4b2')
assert a[136+640*32:-16640]==b[136+640*32:-16640]
assert a==b
for t in range(366):
    def baked(data):
        pal=np.frombuffer(data,'>u2',64,8)
        p=np.frombuffer(data,'u1',32,136+t*32)
        j=np.stack([p>>4,p&15],1)
        return np.where(j,pal[(16 if t>=38 else 0)+j],-1)
    assert np.array_equal(baked(a),baked(b))
rows=[]
for v in REGIONS:
    for n,kind in [(10464,'normal'),(10594,'exclusive'),(10800,'overlap'),(10914,'damage')]:
        x,y=[scene('desert',v,n,r) for r in ('t270h',FINAL)]
        assert np.array_equal(background(x,False),background(y,False))
        for old in (448,452,460,468,456,464,1464,1468,*range(1400,1464,4)):
            if old in (460,468) and kind=='exclusive':continue
            if old in (460,468):u,w,l=old,2,0
            elif old in (456,464,1464,1468):
                u=408 if old in (464,1464) else 412
                w,l=(1 if kind=='damage' else 2),1
            else:u,w,l=old,0,(0 if kind=='exclusive' else 2)
            t=u if w==1 else old
            t,w=u,l
            left,right=colors(tile(x,t),x,w),colors(tile(y,u),y,l)
            assert np.array_equal(left,right),(v,n,old)
            rows.append([v,n,kind,t,w,u,l,int((right>=0).sum()),0])
    for k,n in [('life',10541),('ring',10673),('desert',11550)]:
        assert cram(scene(k,v,n+int(k!="desert")))[32:48]==ch.pce
    print(v,'room, retry and exit verified')
write('shared.csv','region frame bank tile270h line270h tile271 line271 opaque differences',rows)
