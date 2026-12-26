"""Independent hashes of the full sequences and exact cross-region comparison."""
from proof import *
from memory import symbols,word,long
from concurrent.futures import ProcessPoolExecutor
def checkroute(k):
    cases=[(v,rev) for v in REGIONS for rev in ('t270h',FINAL)]
    streams={key:records(folder(key[0],k,key[1])) for key in cases}
    hs={key:{what:hashlib.sha256() for what in ('VRAM','CRAM','SAT','VDP','RGB')} for key in cases}
    errs=Counter()
    counts=Counter()
    events=[];stats=[];cross=[];sums=[];seams=[]
    meta=readmeta('NTSC',k)
    for v in REGIONS:
        m=readmeta(v,k)
        for key in ['locks','deaths','returns','firstenemy']:
            assert meta[key]==m[key]
    def sample(key,n):
        v,rev=key
        r,g,m=next(streams[key])
        assert n==r['n']
        for what,value in [('VRAM',g[0x12425:0x22425]),('CRAM',g[0x22425:0x224a5]),('SAT',g[0x1dc25:0x1de25]),('VDP',g[0x12425:]),('RGB',m)]:
            hs[key][what].update(value)
        if rev==FINAL:
            addr=((g[0x2252a]&127)<<9)
            assert addr==0xb800 and g[0x22532]&63==47
            if n in meta['returns']:
                assert list(map(int,np.argwhere(m>0)[0]))==list(EDGE[v])
            if r['ice'] or n in meta['returns'] or n-1 in meta['returns'] or n-2 in meta['returns']:
                line2=tuple(cram(g))[32:48]
                which=[ch.pce,ch.norm,ch.red].index(line2)
                sp=list(sat(g))
                # All 96 cells at B16..47, rows 9..11. The split is in progress at +46.
                band=readmap(g,0xe000)[16:48,9:12]
                desert=np.concatenate([maps[208:225,9:12],maps[289:304,9:12]])
                diff=int((band!=locked.T).sum())
                diff2=int((band!=desert).sum())
                if r['ice'] and r['load']>=2:assert not diff
                if n-1 in meta['returns'] or n-2 in meta['returns']:assert not diff2
                events.append([v,k,n,r['ice'],r['load'],r['tick'],r['pose'],r['pending'],r['bank'],which,r['ticks'],r['flash'],r['lives'],r['hp'],r['boss'],r['rising'],r['bolts'],r['swords'],r['fx'],r['kind'],r['mana'],r['magic'],len(sp),sum(1 for s in sp if s[5]==688 and live(s)),sum(1 for s in sp if s[5]==959 and live(s)),*hscroll(g),diff,diff2,r['colors']])
                if n in meta['returns'] or n-1 in meta['returns'] or n-2 in meta['returns'] or n+1 in meta['returns']:
                    f=max(f for f in meta['returns'] if f-1<=n)
                    seams.append([v,k,n,n-f+46,r['hp'],r['lives'],r['load'],r['bank'],which,*hscroll(g),diff,diff2,len(sp),sum(live(s) for s in sp),sum(s[5]==688 and live(s) for s in sp),r['colors']])
        return r,g,m
    end=meta['returns'][1]+390
    for n in range(ENTRY['PAL'],end+1):
        frames={key:sample(key,n) for key in cases if n>=ENTRY[key[0]]}
        for v in REGIONS:
            if n<ENTRY[v]:continue
            old,g,q=frames[v,'t270h'];r,b,m=frames[v,FINAL]
            assert g[0x12425:]==b[0x12425:]
            diff=int((m!=q).sum())
            assert diff==(13 if (v,k,n)==('PAL','ring-ring',12019) else 0)
            counts[v]+=diff
        if n<ENTRY['NTSC']:continue
        a,b,c=frames['NTSC',FINAL]
        x,y,z=frames['PAL',FINAL]
        count=int((z!=c).sum())
        different=[u for u in a if a[u]!=x[u]]
        if count or different:
            cross.append([k,n,count,','.join(different)])
    for key in cases:
        assert next(streams[key],None) is None
        v,rev=key
        sums.append([v,k,rev,ENTRY[v],end,end-ENTRY[v]+1,*[h.hexdigest() for h in hs[key].values()]])
    for v in REGIONS:
        frames=end-ENTRY[v]+1
        stats.append([v,k,frames,frames*57344,counts[v],0,frames*65536,0,0,0])
    print('OK',k,len(events),counts,len(cross),flush=True)
    return events,seams,cross,sums,stats
if __name__=='__main__':
    rows=[[] for _ in range(5)]
    with ProcessPoolExecutor(2) as pool:
        for result in pool.map(checkroute,names):
            for rr,rs in zip(rows,result):rr.extend(rs)
    for data,(f,header) in zip(rows,[
        ('banks','region route frame arena guard_load tick pose pending bank cram2 ticks flash lives hp boss rising bolts swords fx kind mana magic entries HUD bossHearts A B skyVsLocked skyVsOrigin colors'),
        ('reloads','region route frame delay hp lives guard_load bank cram2 A B skyVsLocked skyVsOrigin SAT visible hearts colors'),
        ('video-modes','route frame diffRGB fields'),
        ('sha256','region route revision start end frames VRAM CRAM SAT VDP RGB565'),
        ('coverage','region route frames pixels diffRGB270h wrongRGBmodel vramBytes diffVRAM diffCRAM diffSAT')]):
        write(f+'.csv',header,data)
    print('totals',len(rows[0]),len(rows[1]),len(rows[2]),sum(q[2] for q in rows[-1]),sum(q[3] for q in rows[-1]))
