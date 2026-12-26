"""Aggregate continuous executions only after every frame has passed. Run from root."""
from repeat import *
import time
names={'life-life':'Sem revidar','ring-ring':'Tiro alto','10787-10787':'Dois topos','10789-10789':'Topo, voo e anel','red-red':'Invocação','ice-ice':'Gelo e nova tentativa','ice-red':'Gelo e espada','10789-10787':'Topo 468 → dois 460','life-10789':'Sem revidar → topo 468'}
def source(k):return 'contact' if k.split('-')[0]!=k.split('-')[1] else 'turn' if k[0].isdigit() else 'scout'
def folder(v,k,rev=FINAL):return ROOT/source(k)/f'{rev}-{v}'/k
def table(f):
    with f.open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def readmeta(v,k):
    file=folder(v,k)/'audit2/metrics.json'
    return json.loads(file.read_text())
def img(v,k,n,rev=FINAL):
    return Image.open(folder(v,k,rev)/f'gx-{n}.png')
def check():
    totals=[];events=[];rel=[];dma=[];reuse=[];ram=[];budgets=[]
    for v in REGIONS:
        s,t=stamp('t270h',v),stamp(FINAL,v)
        for i,(u,w) in enumerate(zip(s,t)):
            if u!=w:
                assert 33<=i^1<=35
                ram.append([v,hex(0xff7e90+(i^1)),32912+(i^1),u,w])
        base={}
        for k in ['red-red','ice-ice',*[x for x in names if x not in ('red-red','ice-ice')]]:
            d=folder(v,k)
            path=d/'audit2'
            limit=time.monotonic()+1800
            while not (path/'metrics.json').exists():
                assert time.monotonic()<limit,k
                time.sleep(5)
            meta=readmeta(v,k)
            assert not meta['errors'] and meta['paired'],(v,k,meta['errors'])
            l,l2=meta['locks'];a,b=meta['deaths'];u,w=meta['returns']
            assert l==10378 and a+46==u and b+46==w
            p=meta['peak']
            rows=table(path/'events.csv')
            events.extend(rows);dma.extend(table(path/'dma.csv'))
            e1,e2=meta['firstenemy']
            assert e2==w+147
            totals.append([v,k,a,u,l2,b,w,w+1,w+2,e2,w+390,meta['frames'],p['fight'],p['fightN'],p['entries'],p['sprites'],p['pixels'],0])
            for key in ('colors','fight','entries','sprites','pixels'):budgets.append([v,k,key,p[key],p[key+'N']])
            picks={a-3,a,a+1,a+45,u,u+1,u+2,e1,l,l+1,l+15,l+16,l+86,l2-1,l2,l2+1,l2+15,l2+16,l2+86,l2+250,b-3,b,b+1,b+5,b+45,w,w+1,w+2,e2,w+390}
            if k.startswith('ice-') or k=='red-red':picks.update((10894,10896,10901,10902,12143,12145,12151))
            if k=='ring-ring':picks.update((10625,11605,11795))
            for r,g,m in records(folder(v,k,'t270h')):
                if r['n'] in picks:Image.fromarray(rawrgb(m)).save(folder(v,k,'t270h')/('gx-%s.png'%r['n']))
            prev=None
            selected={}
            for r,g,m in records(d):
                n=r['n']
                if n in picks:Image.fromarray(rawrgb(m)).save(d/f'gx-{n}.png')
                if n in (l,l+15,a,u,l2,l2+15,b,w,10894,12143):
                    reuse.append([v,k,n,*[r[z] for z in 'hp lives inv load tick pose boss alive seed bank pending ticks flash rising shot bolts sand swords fx kind mana magic'.split()]])
                    selected[n]=r
                if k=='red-red' and n>=u:
                    base[n-u]=(m.copy(),pinfo(g))
                if n>=w:
                    ref,attrs=base[n-w]
                    delta=int((m!=ref).sum())
                    changes=int(pinfo(g)!=attrs)
                    rel.append([v,k,n,n-w,delta,changes])
                    assert not delta and (not changes or n==w),(v,k,n,delta,changes)
                    if changes:
                        # During the split, line 2 still belongs to the preceding pose.
                        z=pinfo(g)
                        assert z[1:]==attrs[1:] and z[0][:32]==attrs[0][:32] and z[0][48:]==attrs[0][48:]
                if k=='ice-ice' and n>=u:
                    ref,attrs=base[n-u]
                    assert np.array_equal(ref,m) and attrs==pinfo(g),(v,n,'ice')
                if n==l2:
                    assert (r['lives'],r['hp'],r['inv'],r['boss'])==(2,15,0,120)
                if n in (u,w):assert r['lives']==(2 if n==u else 1)
                if n>=u:
                    assert not r['fx']
                    assert all(not life or not freeze for life,freeze in zip(bits(r,'swords')[0::3],bits(r,'swords')[2::3]))
                prev=r
            if k.startswith('ice-'):
                assert selected[10894]['flash']==24 and selected[10894]['mana']==21
                assert selected[10894]['swords'][:6]=='150201'
                assert selected[a]['flash']==22 and selected[u]['fx']==0 and selected[l2]['kind']==8
                assert selected[12143]['flash']==10 and selected[12143]['swords'][:6]=='150200'
            if k=='ice-red':
                assert selected[b]['tick']==504 and selected[b]['flash']==8 and selected[b]['rising']==selected[a]['rising']
            print(v,k,l2,b,w,'PASS',flush=True)
    assert len(dma)==len(totals)*34
    assert len(rel)==len(totals)*391
    for name,records0 in [('events',events),('repeat-dma',dma)]:
        write(name+'.csv',' '.join(records0[0]),[list(row.values()) for row in records0])
    write('afterlife.csv','region route frame offset diffRGB diffActiveVDP',rel)
    write('peaks.csv','region route metric peak frame',budgets)
    write('reuse.csv','region route frame hp lives inv load tick pose boss alive seed bank pending ticks flash rising shot bolts sand swords fx kind mana magic',reuse)
    write('iso-dates.csv','region RAMaddress offsetISO old new',ram)
    write('twice.csv','region route death1 retry1 lock2 death2 retry2 room Yuko enemy end frames peak peakFrame entries sprites pixels errors',totals)
    print('Totals',len(totals),sum(row[11] for row in totals),len(rel),len(dma),len(ram))
def pinfo(g):
    return (tuple(cram(g)),tuple(sat(g)),hscroll(g))
if __name__=='__main__':check()
