"""Lossless GX frame checks for the last life, summons, retry and first enemies."""
from reference import *
import os
RISE={'step10787':10843,'step10789':10845,'red':10943}
ALL={**RETRY,**RISE}
PREV='t270h'
NAMES={'life':'Sem revidar','ring':'Tiro alto','step10787':'Dois topos 460','step10789':'468, voo e anel','red':'Invocação e dano'}
expected=dict.fromkeys(ALL,0)
def path(v,k,r):return ROOT/f'{r}-{v}'/k
def get(d,n):return load(d/f'{n}.gx')
def im(d,n):return pixels(d/f'{n}.png')
def compose(g):
    top=sprites(g)
    return rgb(np.where(top<0,background(g,False),top))
def fixed(v,j):return target(v,'life',RETRY['life']+j)[0]
def live(piece):
    x,y,w,h,l,t,f=piece
    return x<256 and x+w*8>0 and y<224 and y+h*8>0
def compare_hold(v,k,start):
    d=start-46
    a,b=(path(v,k,r) for r in (PREV,FINAL))
    old,new=map(trace,(a,b))
    assert old.keys()==new.keys()
    hp='player_hp' if k=='ring' else 'hp'
    assert int(new[d-1][hp])>0 and int(new[d][hp])==0
    assert int(new[start][hp])==24 and int(new[start]['x' if k in RISE else 'player_x'])==(34 if k in RISE else 32)
    assert list(new)==list(range(min(new),max(new)+1))
    if k in RISE:assert max(new)==start+390
    last=get(a,start-2)
    base=im(a,start-2)
    assert np.array_equal(compose(last),base)
    changes=[];rows=[];vdp=[];edges=[];enemies=[]
    for n,r in new.items():
        ref=old[n]
        assert ref==r,(v,k,n)
        c,w,e,s,p=stats(r)
        assert c<=61 and e<=w//4 and s<=w//16 and p<=w and r['shadow']=='0'
        assert all(not q&~0xeee for q in ch.palette(r))
        ps=json.loads(r['sat'])
        assert len(ps)==e and all(t+sw*sh<=2048 for x,y,sw,sh,l,t,f in ps)
        for key in r:
            if key in ('cram','sat','colors'):continue
            assert r[key]==ref[key],(v,k,n,key,ref[key],r[key])
        if n!=start-1:assert r['sat']==ref['sat'],(v,k,n)
        if n not in (start-1,start):assert r['cram']==ref['cram'],(v,k,n,'cram')
        if k in RISE and n<10740:continue
        g0,g=get(a,n),get(b,n)
        assert g0[0x12425:0x22550]==g[0x12425:0x22550],(v,k,n)
        pal=cram(g)
        assert tuple(pal)==ch.palette(r) and list(sat(g))==[tuple(s) for s in ps]
        before,img=im(a,n),im(b,n)
        h0,h=hscroll(g0),hscroll(g)
        assert h==h0,(v,k,n,h,h0)
        diff=(before!=img).any(2)
        count=int(diff.sum())
        if n==start-1:
            assert pal==cram(last) and list(sat(g))==list(sat(last))
            assert np.array_equal(img,base) and np.array_equal(compose(g0),before)
            assert count==expected[k],(v,k,count)
            dest,src=sprites(g),sprites(g0)
            assert np.array_equal(dest!=src,diff)
            for y,x in zip(*np.where(diff)):
                # Topmost opaque SAT entry, not the whole sprite's bounding box.
                for xx,yy,ww,hh,ll,tt,ff in sat(g):
                    if 0<=x-xx<ww*8 and 0<=y-yy<hh*8:
                        idx=tile(g,tt,ww,hh)[::-1 if ff&2 else 1,::-1 if ff&1 else 1][y-yy,x-xx]
                        if not idx:continue
                        assert tt in (460,468,448,452) or 1400<=tt<1464
                        changes.append([v,k,n,x,y,tt,ll,int(idx),bytes(before[y,x]).hex(),bytes(img[y,x]).hex()])
                        break
                else:raise AssertionError((x,y))
        elif n!=start:
            assert count==0,(v,k,n,bounds(diff))
        if d<=n<start:
            assert int(r[hp])==0 and h==(-1280,-640)
            assert np.array_equal(compose(g),img),(v,k,n,'composite',bounds((compose(g)!=img).any(2)))
            assert any(ch.body(q) for q in ps)
            if n>d:assert not any(q[5]==688 and live(q) for q in ps)
            if n>d:
                assert r['sat']==old[start-2]['sat']
                if k!='red' or n>=10902:assert np.array_equal(img,base),(v,k,n)
            if k in RISE:
                assert r['rising']==new[d]['rising'] and r['tick']==new[d]['tick']
                assert int(r['timer'])==start-1-n and r['dead']=='1'
                assert int(r['flash'])==(8 if k=='red' else 0)
                # Age n in 68K RAM is displayed at n+1, even on a lethal hit.
                pieces=[]
                for x,age in json.loads(new[n-1]['rising']):
                    if not age:continue
                    if age<32:
                        alt=((age-1)//2)&1
                        pieces.extend([(x-8,160,1,408 if alt else 412),(x-8,160,0,468 if alt else 460)])
                    else:pieces.append((x-9,168-2*(age-32),2,448+4*(((age-32)//2)&1)))
                actual=[(x,y,l,t) for x,y,sw,sh,l,t,f in ps if t in (408,412,448,452,460,468)]
                assert sorted(actual)==sorted(pieces),(v,k,n,actual,pieces)
                assert all(q[4]==2 for q in ps if ch.shot(q))
                red=k=='red' and 10896<=n<10902
                assert pal[32:48]==(ch.red if red else ch.norm)
                data=asset('phase4b2')
                assert pal[1:16]==struct.unpack_from('>15H',data,136+(398 if red else 396)*32+2)
                assert pal[29:32]==tuple(ch.pce[i] for i in (9,6,7))
                assert vram(g,408,8)==data[136+408*32:136+416*32] and vram(g,448,24)==data[-16640:-16640+768]
        if n in (start,start+1):
            j=n-start
            truth=fixed(v,j)
            assert np.array_equal(truth,img),(v,k,n,bounds((truth!=img).any(2)))
            assert e==1 and s==p==0 and ps[0][:4]==[-128,-128,1,1]
            assert h==((0,0) if j else (-1280,-640))
            if not j:
                assert pal[:16]==cram(get(a,start))[:16] and pal[16:]==cram(last)[16:]
                yy,xx=EDGE[v]
                assert tuple(np.argwhere(img.any(2))[0])==(yy,xx)
                edges.append([v,k,n,*map(int,np.argwhere(before.any(2))[0]),yy,xx,count,0])
            else:
                assert pal[32:48]==ch.pce and np.array_equal(rgb(background(g,True)),img)
        if n>=start+2:
            assert pal[32:48]==ch.pce
            if n==start+2:
                assert sum(q[5]==688 and live(q) for q in ps)==3
                assert ps[0][4]==3 and live(ps[0])
            if any(q[4]==2 and live(q) for q in ps):enemies.append(n)
        # Preserve even inactive differences in the native VRAM log.
        x0,x=(np.frombuffer(z,'<u2',32768,0x12425) for z in [g0,g])
        ids=np.flatnonzero(x0!=x)
        if len(ids):
            assert n in (start-1,start),(v,k,n,len(ids),hex(ids[0]*2))
            for i in ids:
                u,w0=int(x0[i]),int(x[i])
                if 0xb800<=i*2<0xba00:
                    assert i%4==2 and u^w0==0x4000 and ((u&2047) in (448,452) or 1400<=(u&2047)<1464)
                else:assert 0xc000<=i*2<0xf000
                vdp.append([v,k,n,f'{i*2:04X}',f'{u:04X}',f'{w0:04X}'])
        rows.append([v,k,n,r[hp],r.get('timer',''),r.get('rising',''),int(pal[32:48]==ch.red),sum(q[5]==688 and live(q) for q in ps),e,s,p,c,*h,count,len(ids),sum(u!=w for u,w in zip(cram(g0),pal))])
    if k in RISE:assert enemies
    if k=='red':
        assert new[10894]['boss']=='114' and new[10893]['boss']=='120'
        assert [n for n,r in new.items() if ch.palette(r)[32:48]==ch.red]==list(range(10896,10902))
    assert len(changes)==expected[k]
    print(v,k,d,start,len(rows),'colors',max(r[11] for r in rows),'fix',len(changes),Counter(r[5] for r in changes),'enemy',enemies[:1],flush=True)
    return rows,changes,vdp,edges
if __name__=='__main__':
    results=[compare_hold(v,k,f) for v in REGIONS for k,f in ALL.items()]
    for i,(title,cols) in enumerate([('freeze','region run frame hp timer ages red hearts entries sprites pixels colors hscrollA hscrollB diffRGB diffVRAM diffCRAM'),('fixes','region run frame x y tile line index rgb270h rgb271'),('freeze-vram','region run frame addr hex270h hex271'),('edges','region run frame oldY oldX y x diffRGB residual')]):
        write(title+'.csv',cols,[row for result in results for row in result[i]])


