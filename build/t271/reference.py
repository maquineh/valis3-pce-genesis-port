"""Frame references independent of the candidate. Only the original video cut is blank."""
from render import *

ENTRY={'NTSC':9615, 'PAL':9597}
EDGE={'NTSC':(90,0), 'PAL':(39,34)}
RETRY={'life':10541,'ring':10673}
def bounds(mask):
    ys,xs=np.where(mask)
    return (int(mask.sum()),int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())) if len(ys) else (0,)*5
def hscroll(b):
    addr=(b[0x22532]&63)*1024
    return struct.unpack_from('<2h',b,0x12425+addr)

@lru_cache(None)
def target(v,k,n):
    phase=cleared(k,n)
    assert phase
    prev=scene(k,v,RETRY[k]-1,'t267b')
    entry=scene('desert',v,ENTRY[v],'t267b')
    assert hscroll(prev)==(-1280,-640) and hscroll(entry)==(0,0)
    fixed=rgb(background(entry if phase==2 else prev,phase==2))
    if phase==1:
        y,x=EDGE[v]
        fixed[:y]=0
        fixed[y,:x]=0
    else:
        assert np.array_equal(fixed,rgb(background(scene(k,v,n,'t267b'),True)))
    old=pixels(read(k,v,'t267b')/f'{n}.png')
    mask=(old!=fixed).any(2)
    expected={('NTSC',2):(25,0,23,97,99),('PAL',1):(219,0,7,193,223)}
    assert bounds(mask)==expected.get((v,phase),(0,)*5)
    # Verify the cause by composing the just-written map at the preceding scroll.
    late=rgb(background(scene(k,v,n,'t267b'),False))
    if mask.any():assert np.array_equal(old[mask],late[mask])
    return fixed,old,mask

def retry_delta(v,k,n,a,old,im):
    # Reconstruct the old RGB independently. The SAT and terrain deltas
    # must be disjoint. There is no tolerance or mask on the final RGB.
    fixed,base,mask=target(v,k,n)
    sp=sprites(a)
    if cleared(k,n)==1:
        y,x=EDGE[v]
        sp[:y]=-1
        sp[y,:x]=-1
    expected=np.where((sp>=0)[:,:,None],rgb(sp),base)
    assert np.array_equal(expected,old),(v,k,n,'source')
    assert np.array_equal(old[mask],base[mask])
    change=(expected!=fixed).any(2)
    delta=(old!=im).any(2)
    return [int(delta.sum()),int((delta&~change).sum()),int((change&~delta).sum()),int((im!=fixed).any(2).sum())]
