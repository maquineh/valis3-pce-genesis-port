"""All frames in STAGE4B3. Freeze tests additionally reconstruct the expected new pixels."""
from freeze import *
rows=[]
for v in REGIONS:
    for k in ('desert','life','ring'):
        a,b=[read(k,v,r) for r in (PREV,FINAL)]
        ta,tb=map(trace,(a,b))
        assert ta.keys()==tb.keys() and len(ta)==dict(desert=2036,life=184,ring=317)[k]
        if k=='desert':
            x,y=[np.loadtxt(d.parent/'check-stage4'/'route.csv',delimiter=',',dtype=int) for d in (a,b)]
            assert np.array_equal(x,y) and len(x)==26163
        for n,r in tb.items():
            c,w,e,s,p=stats(r)
            assert c<=61 and e<=w//4 and s<=w//16 and p<=w and r['shadow']=='0'
            assert all(not z&~0xeee for z in ch.palette(r))
            assert all(t+tw*th<=2048 for _,_,tw,th,l,t,f in json.loads(r['sat']))
            if True:
                assert ta[n]==r,(v,k,n)
            delta=int((im(a,n)!=im(b,n)).any(2).sum())
            assert delta==(expected[k] if k!='desert' and n==RETRY[k]-1 else 0),(v,k,n,delta)
            rows.append([v,k,n,c,w,e,s,p,delta])
        print(v,k,len(tb),max((int(r['colors']),n) for n,r in tb.items()),flush=True)
assert len(rows)==5074
write('desert.csv','region run frame colors width entries sprites pixels vs270h',rows)
