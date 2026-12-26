"""Match opaque bounds of the guardian, without other SAT objects or display clipping."""
from compare import *
from checks import body
def mdbody(s):
    return s[4]==1 and not 1260<=s[5]<=1326
def form(b,parts):
    a=np.zeros((480,600),dtype='u1')
    for x,y,w,h,l,t,f in reversed(parts):
        x+=140;y+=140
        src=tile(b,t,w,h)[::-1 if f&2 else 1,::-1 if f&1 else 1]
        dst=a[y:y+8*h,x:x+8*w]
        dst[src>0]=src[src>0]
    y,x=np.where(a)
    return a[y.min():y.max()+1,x.min():x.max()+1]
def mdforms():
    cache={}
    for n,r in trace(ROOT/'MD'/'28').items():
        ps=list(filter(mdbody,json.loads(r['sat'])))
        if not ps:continue
        key=tuple((x-ps[0][0],y-ps[0][1],w,h,t,f) for x,y,w,h,l,t,f in ps)
        if key not in cache:cache[key]=(n,form(cart(28,n),ps))
    return list(cache.values())
def cdforms(rev,v):
    used={}
    for n,r in trace(read('guard',v,rev)).items():
        ps=list(filter(body,json.loads(r['sat'])))
        if not ps or ps[0][5] in used:continue
        used[ps[0][5]]=(n,form(scene('desert',v,n,rev),ps))
    return used
if __name__=='__main__':
    rom=mdforms()
    for t,(n,g) in cdforms(sys.argv[1],'NTSC').items():
        best=sorted((int(((a==0)!=(g==0)).sum()),int((a!=g).sum()),k,m) for k,md in rom for m,a in enumerate([md,md[:,::-1]]) if md.shape==g.shape)
        print(t,n,g.shape,(g>0).sum(),best[:1])
