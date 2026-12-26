"""Generate an evidence sheet directly from GX 4bpp tile buffers and CRAM.
Pieces are oriented as in the port. No resampling except integer pixel zoom."""
from audit import *
from PIL import ImageDraw,ImageFont
paper='#0d1624';panel='#152338';muted='#a8bbd0';white='#f4f8fd';cyan='#73ddd5';amber='#ffcd83'
def font(n,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),n)
def label(img,x,y,text,n=16,color=white,bold=False):
    ImageDraw.Draw(img).text((x,y),text,font=font(n,bold),fill=color,anchor='lt')
def rect(img,x,y,w,h,color):
    ImageDraw.Draw(img).rectangle((x,y,x+w-1,y+h-1),fill=color)
def scene(k,v,f,rev=None):
    return load(read(k,v,rev)/f'{f}.gx')
def cart(k,f):
    return load((ROOT if k==28 else Path('build/t263'))/'MD'/str(k)/f'{f}.gx')
def tile(b,t,w=2,h=2):
    raw=np.frombuffer(vram(b,t,w*h),'u1')
    return np.stack([raw>>4,raw&15],axis=1).reshape(w,h,8,8).transpose(1,2,0,3).reshape(8*h,8*w)
def quarter(b,t):
    return np.block([[tile(b,t+i*8+j*4) for j in range(2)] for i in range(2)])
def colors(a,b,l):
    line=np.array(cram(b)[l*16:l*16+16],int)
    return np.where(a,line[a],-1)
def pic(a):
    rgb=np.stack([((a>>s)&7)*255//7 for s in [1,5,9]],axis=2).astype('u1')
    rgb[a<0]=[36,51,74]
    return Image.fromarray(rgb)
def reference():
    md=cart(28,1000)
    for j in range(4):
        t=1400+16*j
        if j in (0,2):
            s=1268 if j==0 else 1297
            x=np.vstack([tile(md,s,4,2),tile(md,s+8,4,2)])
        else:
            s=1284 if j==1 else 1314
            x=np.vstack([np.pad(tile(md,s,2,1),((0,0),(8,8))),tile(md,s+2,4,1),
                         tile(md,s+6,4,1),np.pad(tile(md,s+10,3,1),((0,0),(8,0) if j==1 else (0,8)))])
        yield 'Anel',s,t,x,colors(x,md,1)
    for i in (0,4):
        t=448+i
        x=tile(md,1260+i)
        yield 'Invocação',1260+i,t,x,colors(x,md,1)
def series(v,guard_only=False):
    g0,g=[scene('guard',v,10644,r) for r in ['t263b',FINAL]]
    for kind,s,t,x,md in reference():
        fn=quarter if t>=1400 else tile
        yield ('Guardião',kind,28,s,t,md,colors(fn(g0,t),g0,0),colors(fn(g,t),g,2))
    if guard_only:return
    a0,a=[scene('ashura',v,18630,r) for r in ['t263b',FINAL]]
    f=8976 if v=='NTSC' else 8892
    z0,z=[scene('glames',v,f,r) for r in ['t263b',FINAL]]
    md=cart(29,944)
    for j in range(4):
        t=1340+16*j
        x=tile(md,1217,4,4) if j%2==0 else np.vstack([tile(md,t0,4,2) for t0 in (1209,1201)])
        if j>=2:x=x[::-1,::-1]
        yield ('Ashura','Cristal',29,1217 if j%2==0 else '1209+1201',t,colors(x,md,3),colors(quarter(a0,t),a0,0),colors(quarter(a,t),a,0))
    for j,(s,fx,fy) in enumerate([(1311,-1,-1),(1309,-1,1),(1311,-1,1),(1315,1,1),(1319,-1,1),(1323,-1,1)]):
        md=cart(24,2880 if j<3 else 2072 if j==3 else 2816)
        t=1320+4*j
        x=tile(md,s,1 if j==1 else 2,2)[::fy,::fx]
        if j==1:x=np.pad(x,((0,0),(8,0)))
        yield ('Glames',['Arco','Arco','Arco','Esfera','Dardo','Dardo'][j],24,s,t,colors(x,md,1),colors(tile(z0,t),z0,2),colors(tile(z,t),z,2))

def original(j):
    b=Path('build/t263/phase4b2-original.bin').read_bytes()[-16640:]
    def part(i):
        raw=np.frombuffer(b,'u1',128,128*i)
        return np.stack([raw>>4,raw&15],axis=1).reshape(2,2,8,8).transpose(1,2,0,3).reshape(16,16)
    if j>=4:return part(j-4)
    return np.block([[part(112+j*4+y*2+x) for x in range(2)] for y in range(2)])

def compare():
    reference28=list(reference())
    rows=[];hist=[];delta=[]
    frames=[91,92,93,94,99,100]
    for v in REGIONS:
        g0,g=[scene('guard',v,10644,r) for r in ['t263b',FINAL]]
        sums=Counter()
        for j,(name,kind,room,md,t,a,b,c) in enumerate(series(v)):
            assert np.array_equal(a<0,b<0) and np.array_equal(a<0,c<0)
            assert np.array_equal(a,c),(v,t,np.argwhere(a!=c))
            count=int((a>=0).sum())
            rows.append([v,name,kind,room,md,t,count,int((a!=b).sum()),int((a!=c).sum()),int(((a<0)!=(c<0)).sum())])
            if j>=6:
                assert np.array_equal(a,b)
                continue
            _,_,_,orig,_=reference28[j]
            fn=quarter if j<4 else tile
            source=original(j)
            assert np.array_equal(source==0,orig==0)
            before,after=fn(g0,t),fn(g,t)
            assert np.array_equal(before==0,after==0)
            counts=Counter(zip(source.flat,orig.flat,before.flat,after.flat,a.flat,b.flat,c.flat))
            for (p,m,i,k,x,y,z),n in sorted(counts.items()):
                hist.append([v,frames[j],md,t,p,m,i,k,*(f'{u:03X}' if u>=0 else '-' for u in (x,y,z)),n])
            for y,x in np.argwhere(a!=b):
                sums[f'{a[y,x]:03X}']+=1
                delta.append([v,frames[j],t,x,y,source[y,x],orig[y,x],before[y,x],after[y,x],
                              *(f'{im[y,x]:03X}' for im in (a,b,c))])
        assert sums=={'020':252,'666':96,'888':217,'EEE':2},sums
        for boss in ('Guardião','Ashura','Glames'):
            print(v,boss,np.sum([row[6:] for row in rows if row[0]==v and row[1]==boss],axis=0))
    write('tiles.csv','region boss kind room firstMD firstPort opaque mismatches263b mismatches271 alphaChanges',rows)
    write('indices.csv','region framePCE firstMD firstPort indexPCE indexMD index263b index271 md old new pixels',hist)
    write('attack-indices.csv','region framePCE firstPort x y indexPCE indexMD index263b index271 md old new',delta)

if __name__=='__main__':compare()
