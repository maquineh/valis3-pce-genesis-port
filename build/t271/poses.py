"""Independent check of all ten body descriptors, including unscheduled PCE frame 83."""
from body import *
from checks import variants
registered={75:(976,680),76:(1040,707),77:(1088,714),79:(1176,959),80:(1232,967)}
def descriptors(frame,src):
    off=len(src)-130*128-114*(22-(frame-75))
    n=struct.unpack_from('>H',src,off)[0]
    rows=[]
    for j in range(n):
        x,y,t=struct.unpack_from('>bbH',src,off+2+4*j)
        rows.append([x,y,2,2,2,t,0])
    return rows
def shape(frame,v,rev):
    path=Path('build/stg1a-rooftops-20261212')/f'{rev}-{v}'/'input/res/gfx/phase4b2.bin'
    ps=descriptors(frame,path.read_bytes())
    return form(scene('desert',v,10911,rev),ps)
def mdpose(k,folder='MD'):
    b=load(ROOT/folder/'28'/f'{k}.gx')
    return form(b,list(filter(mdbody,sat(b))))[:,::-1]

import checks as ch
def verify(v):
    a,b=[cdforms(r,v) for r in ('t270h',FINAL)]
    assert len(a)==len(b)==9
    data=asset('phase4b2')
    ref=(ROOT/'base/phase4b2.bin').read_bytes()
    rows=[]
    alt={76:680,77:688,79:896,80:904}
    md28=ROOT/('MD-PAL' if v=='PAL' else 'MD')/'28'
    d=load(md28/('964.gx' if v=='PAL' else '1032.gx'))
    damaged=scene('desert',v,10914)
    assert cram(d)[16:32]==cram(damaged)[32:48]==ch.red
    for f in registered.keys() | {78,81,82,83,84}:
        t=descriptors(f,data)[0][5]
        assert descriptors(f,data)==descriptors(f,ref)
        n=b[t][0] if t in b else ''
        assert bool(n)==(f!=83)
        x,y=shape(f,v,'t270h'),shape(f,v,FINAL)
        assert np.array_equal(x,y)
        if n:
            assert a[t][0]==n and np.array_equal(b[t][1],y) and np.array_equal(a[t][1],x)
        # Pose 83 has no SAT occurrence. Check its unchanged bank against an
        # actual PCE-only palette sample. Never count it towards normalVsMD.
        old,cur=[scene('desert',v,n or 10397,r) for r in ('t270h',FINAL)]
        if f not in registered:
            assert cram(old)[32:48]==cram(cur)[32:48]==ch.pce
            assert np.array_equal(colors(x,old,2),colors(y,cur,2))
            rows.append([v,f,t,n,'','',int((y>0).sum()),0,0,'','','','',y.size,0])
            continue
        tile0,k=registered[f]
        assert tile0==t
        z=mdpose(k)
        refmd=cart(28,k)
        # Canonical USA normal frames in both comparisons. The forced-PAL
        # trace has a different clock and no identical pose 75.
        sample=alt.get(f,680) if v=='PAL' else k
        live=load(md28/f'{sample}.gx')
        if v=='PAL' and f in alt:assert np.array_equal(z,mdpose(sample,'MD-PAL'))
        assert cram(cur)[32:48]==cram(live)[16:32]==cram(refmd)[16:32]==ch.norm
        assert cram(old)[32:48]==ch.norm
        normal=colors(z,refmd,1)
        before=int((colors(x,old,2)!=normal).sum())
        after=int((colors(y,cur,2)!=normal).sum())
        flash=int((colors(y,damaged,2)!=colors(z,d,1)).sum())
        assert np.array_equal(y,z) and after==flash==0
        rows.append([v,f,t,n,k,sample,int((y>0).sum()),int((y!=z).sum()),int(((y>0)!=(z>0)).sum()),flash,before,after,int((normal!=colors(y,live,1)).sum()),int(y.size),''])
    counts=np.sum([r[6:14] for r in rows if r[4]],axis=0)
    print(v,'opaque index contour damage T270h normalVsMD region area',counts)
    assert tuple(counts)==(13992,0,0,0,0,0,0,23296)
    return sorted(rows)
if __name__=='__main__':
    write('poses.csv','region posePCE firstTile frameCD frameMD paletteFrameMDRegion opaque indexErrors contourErrors damageVsMD normalT270hVsMD normalVsMD normalVsRegion area exclusiveVs270h',[r for v in REGIONS for r in verify(v)])
