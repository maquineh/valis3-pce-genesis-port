"""Validate the complete retry frames, the old seam coordinates, timing and SAT."""
from reference import *
rows=[]
changes=[]
states=[]
for v in REGIONS:
    for k,n in [('desert',11550),*RETRY.items()]:
        def edge(im):
            y,x=np.where(im.any(2));i=-1 if k=='desert' else 0
            return (int(y[i]),int(x[i])) if len(y) else (-1,-1)
        dirs=[read(k,v,rev) for rev in ('t263b','t267b',FINAL)]
        for j in range(1 if k=='desert' else 3):
            f=n+j
            a,b,c=[pixels(d/f'{f}.png') for d in dirs]
            da,db=[int((im!=c).any(2).sum()) for im in (a,b)]
            y,x=edge(c)
            orig,prev,cur=[load(d/f'{f}.gx') for d in dirs]
            sat0,sat1=list(sat(prev)),list(sat(cur))
            base=scene(k,v,f,'t270h')
            assert sat0==sat1 and np.array_equal(c,pixels(read(k,v,'t270h')/f'{f}.png')),(v,k,f)
            if k=="desert" or j:assert cram(cur)==cram(base)
            # Compare planes and HScroll. maps.py classifies even unused SAT attributes.
            assert np.array_equal(vram(base,1488,560),vram(cur,1488,560)) or not j
            assert edge(b)==edge(c) and (j==1 or edge(a)==edge(c)),(v,k,f,edge(a),edge(b),edge(c))
            assert hscroll(cur)==hscroll(prev)
            residual=count=0
            if k=='desert':
                assert not da and not db and (y,x)==((34,187) if v=='NTSC' else (-1,-1))
            elif j<2:
                if j==0:
                    assert (y,x)==EDGE[v] and np.array_equal(a[y],c[y]) and np.array_equal(b[y],c[y])
                    assert hscroll(cur)==(-1280,-640)
                    assert np.array_equal(background(scene(k,v,n-1),False),background(scene(k,v,n-1,'t267b'),False))
                    tr=trace(dirs[-1])
                    hp='hp' if k=='life' else 'player_hp'
                    assert tr[n-46][hp]=='0' and tr[n-47][hp]!='0'
                    assert all(tr[z][hp]=='0' for z in range(n-46,n))
                    assert tr[f][hp]=='24' and tr[f]['player_x']=='32'
                else:
                    assert hscroll(cur)==(0,0)
                    assert np.array_equal(background(cur,True),background(scene('desert',v,ENTRY[v],'t267b'),True))
                assert len(sat1)==1 and sat1[0][:4]==(-128,-128,1,1)
                fixed,old,mask=target(v,k,f)
                count=int(mask.sum())
                residual=int((fixed!=c).any(2).sum())
                assert residual==0 and db==count,(v,k,f,residual,db,count)
                assert np.array_equal(a[mask],b[mask])
                for src,im in [(orig,a),(prev,b)]:
                    assert not any(check_pair(v,k,f,im,c,src,cur)[1:])
                for yy,xx in zip(*np.where(mask)):
                    def color(im):return bytes(im[yy,xx]).hex()
                    changes.append([v,k,f,xx,yy,color(a),color(b),color(fixed),color(c)])
                # Only inspect post-frame maps as diagnostics, not as first-frame truth.
                for rev,g in [('t267b',prev),(FINAL,cur)]:
                    def colset(t):
                        return np.frombuffer(vram(g,t,128),'>u2').reshape(32,64)[:28,:33].T
                    m=np.frombuffer(asset('phase4b2'),'>u2',304*28,136+640*32).reshape(304,28)
                    cols=[]
                    for slot,start in [(1536,0),(1792,192)]:
                        same=(colset(slot)==m[start:start+33]).all(1)
                        cols.extend([np.count_nonzero(same),int(same[32])])
                        if j:assert same.all()
                    states.append([v,k,f,rev,*hscroll(g),*cols])
            else:
                assert not da and not db and sat1[0][:2]==(24,73)
            rows.append([v,k,f,y,x,da,db,len(sat0),len(sat1),count,residual])
    n=ENTRY[v]
    for rev in ('t263b','t267b','t270h',FINAL):
        d=read('desert',v,rev)
        assert min(f for f,r in trace(d).items() if int(r['colors'])>10)==n
        assert np.array_equal(pixels(d/f'{n}.png'),pixels(read('desert',v)/f'{n}.png'))
        iso=Path(f'build/stg1a-rooftops-20261212/{rev}-{v}/valis3.iso').read_bytes()
        idx=iso.index(b'STAGE4B3.MMD')-33
        size=int.from_bytes(iso[idx+10:idx+14],'little')
        assert (size+2047)//2048==55
        print(v,rev,size,'bytes, 55 sectors, first lit',n)
assert len(changes)==488
write('timing.csv','region run frame y edgeX frameVs263b frameVs267b sat267b sat271 oldResidual residual',rows)
write('corrections.csv','region run frame x y rgb263b rgb267b reference rgb271',changes)
write('scroll.csv','region run frame revision scrollA scrollB matchingA matchesA32 matchingB matchesB32',states)
print(rows)
