"""Compare CADENCE, SAT, visible poses and palette indices independently."""
from body import *
import checks as ch
rows=[];satrows=[];profiles=[];palrows=[]
def line(r,l):
    return tuple(int(x,16) for x in r['cram'].split(',')[16*l:16*l+16])
def drops(d,hp):
    return [n for n in d if n-1 in d and hp(n)<hp(n-1)]
def assess(label,v,d,hp,hits):
    md=label=='MD'
    frames={n for h in hits for n in range(h+2,h+8)}
    if md:assert frames=={n for n,r in d.items() if line(r,1)==ch.red}
    else:assert frames=={n for n,r in d.items() if line(r,2)==ch.red}
    pred=mdbody if md else body
    for h in hits:
        present=[];lit=[];shots=[]
        for n in range(h,h+11):
            r=d[n]
            ps=json.loads(r['sat'])
            pieces=[s for s in ps if pred(s)]
            other=[s for s in ps if 1260<=s[5]<=1326] if md else [s for s in ps if ch.shot(s)]
            if pieces:present.append(n)
            if other:shots.append(n)
            if n in frames:lit.append(n)
            if md:assert line(r,1)==(ch.red if n in frames else ch.norm)
            else:
                normal=ch.norm if pieces[0][5] in ch.matched else ch.pce
                assert line(r,2)==(ch.red if n in frames else normal),(v,n)
            satrows.append([label,v,h,n,n-h,int(n in frames),len(pieces),len(other),sum(ch.base(s) for s in ps) if not md else '',r['colors']])
        assert len(present)==11 and lit==list(range(h+2,h+8)),(label,v,h,present,lit)
        rows.append([label,v,h,hp(h-1),hp(h),lit[0],lit[-1],len(lit),len(present),len(set(shots)&set(lit))])
    print(label,v,len(hits),'hits',len(frames),'red, all 11 body samples per hit',flush=True)
    return frames
for v,folder in [('NTSC','MD'),('PAL','MD-PAL')]:
    d=trace(ROOT/folder/'28')
    def hp(n):return next(a[4] for a in json.loads(d[n]['actors']) if a[1]==0x5c)
    hits=drops(d,hp)
    assert hits==([858,1028,1096,1207,1234] if v=='NTSC' else [960,1130,1203,1233])
    assess('MD',v,d,hp,hits)
for i in range(1,16):
    palrows.append(['body',1,i,f'{ch.norm[i]:03X}',f'{ch.red[i]:03X}',2,i])
for j in ch.attack.values():
    palrows.append(['attacks',1,j,f'{ch.norm[j]:03X}',f'{ch.red[j]:03X}',2,j])
    palrows.append(['attacksPCE',1,j,f'{ch.norm[j]:03X}','',0,j])
for v in REGIONS:
    d=trace(read('guard',v))
    hp=lambda n:int(d[n]['hp'])
    hits=drops(d,hp)
    assert hits==list(range(10912,11122,11)) and not hp(hits[-1])
    frames=assess('CD',v,d,hp,hits[:-1])
    a=trace(read('guard',v,'t270h'))
    hidden=[]
    for n,r in d.items():
        red,restore=ch.window(n)
        if restore:hidden.append(n)
        assert red==(n in frames)
        ch.guard(a[n],r,'guard',n)
    assert len(hidden)==95
    redstate=scene('desert',v,10914)
    md=cart(28,1032) if v=='NTSC' else load(ROOT/'MD-PAL/28/964.gx')
    for j,(name,s,t,x,_) in enumerate(reference()):
        source=colors(x,md,1)
        actual=colors((quarter if t>=1400 else tile)(redstate,t),redstate,2)
        assert np.array_equal(source,actual)
        profiles.append([v,'attack',t,s,'',int((source>=0).sum()),0,0])
    # Registered poses must agree on all indices, including transparency.
    ref=cdforms('t266e',v)
    for t,(n,a) in cdforms(FINAL,v).items():
        assert n==ref[t][0]
        if t not in (976,1176,1232,1040,1088):
            assert np.array_equal(a,ref[t][1])
            continue
        k={976:680,1176:959,1232:967,1040:707,1088:714}[t]
        b=cart(28,k)
        x=form(b,list(filter(mdbody,sat(b))))[:,::-1]
        assert np.array_equal(a,x),(t,n,int((a!=x).sum()))
        assert (a!=ref[t][1]).sum()=={976:128,1176:0,1232:16,1040:53,1088:52}[t]
        diff=colors(a,redstate,2)!=colors(x,md,1)
        profiles.append([v,'body',t,k,n,int((a>0).sum()),int(diff.sum()),int(((a>0)!=(x>0)).sum())])
    ring=trace(read('ring',v))
    hp=lambda n:int(ring[n]['hp'])
    hits=[n for n in drops(ring,hp) if n<10628]
    assert hits==[10458,10469,10480,10607,10618]
    assess('CD-ring',v,ring,hp,hits)
write('damage.csv','system region hit hpBefore hpAfter firstRed lastRed countRed bodyOf11 redWithShots',rows)
write('sat.csv','system region hit frame delay red bodyParts shotParts baseParts colors',satrows)
write('damage-cram.csv','part lineMD slotMD normalMD hitMD lineCD slotCD',palrows)
write('profiles.csv','region part tileCD tileOrFrameMD frameCD opaqueCD redDifferences maskDifferences',profiles)
print(profiles[:11])
