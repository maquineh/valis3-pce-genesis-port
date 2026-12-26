"""Compose Genesis Plus GX RGB565 from native 4bpp data, respecting SAT order and flips."""
from compare import *
import checks as ch
def rgb(c):
    # GX normal intensity yields 0,34,..238 in 8 bits, then truncates to 565.
    return np.stack([(c>>s&7)*17//z*255//(128//z-1) for s,z in [(1,4),(5,2),(9,4)]],axis=-1).astype('u1')

def background(b,start):
    # H32, 64-column planes. Reconstruct from the live VRAM and CRAM.
    def plane(t,x):
        m=np.frombuffer(vram(b,t,128),'>u2').reshape(32,64)[:28,np.arange(x,x+32)%64]
        assert not (m&0x1800).any()
        p=np.frombuffer(vram(b,0,640),'u1').reshape(640,8,4)[m&2047]
        i=np.stack([p>>4,p&15],axis=-1).reshape(28,32,8,8)
        c=np.array(cram(b))[i+((m>>9)&48)[:,:,None,None]]
        return np.where(i,c,-1).transpose(0,2,1,3).reshape(224,256)
    a=plane(1536,0 if start else 160)
    z=plane(1792,0 if start else 80)
    return np.maximum(0,np.where(a<0,z,a))

def sprites(b):
    field=np.full((224,256),-1,dtype='i2')
    palette=np.array(cram(b))
    for x,y,w,h,l,t,f in reversed(list(sat(b))):
        x0,y0=max(0,x),max(0,y)
        x1,y1=min(256,x+8*w),min(224,y+8*h)
        if x1<=x0 or y1<=y0:continue
        bit=tile(b,t,w,h)[::-1 if f&2 else 1,::-1 if f&1 else 1]
        bit=bit[y0-y:y1-y,x0-x:x1-x]
        view=field[y0:y1,x0:x1]
        view[bit>0]=palette[16*l+bit[bit>0]]
    return field

def cleared(k,n):
    if k=='life' and n in (10541,10542):return n-10540
    if k=='ring' and n in (10673,10674):return n-10672
    return 0

def check_pair(v,k,n,old,im,a,b):
    # Compare the RGB delta with the exact difference in opaque CRAM words.
    # Where an outline or sprite was removed expose the actual plane beneath.
    phase=cleared(k,n)
    if phase:
        assert list(sat(b))[0][:4]==(-128,-128,1,1) and len(list(sat(b)))==1
        from reference import retry_delta
        return retry_delta(v,k,n,a,old,im)
    src,dst=sprites(a),sprites(b)
    if (src<0).any() and not np.array_equal(src<0,dst<0):
        uncovered=(src<0)!=(dst<0)
        bg=background(b,False)
        src[uncovered&(src<0)]=bg[uncovered&(src<0)]
        dst[uncovered&(dst<0)]=bg[uncovered&(dst<0)]
    mask=src!=dst
    delta=(old!=im).any(2)
    out=delta&~mask
    missing=mask&~delta
    mismatch=np.count_nonzero((rgb(src[mask])!=old[mask]).any(1)|(rgb(dst[mask])!=im[mask]).any(1))
    return [int(delta.sum()),int(out.sum()),int(missing.sum()),int(mismatch)]

