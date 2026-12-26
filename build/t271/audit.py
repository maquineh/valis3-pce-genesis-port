"""Compare controller-only routes; check every duel frame and sampled VRAM/PNG pairs."""
from probe import *
from PIL import Image
from collections import Counter
from functools import lru_cache
import re
NAMES=['roof','keep','sword','trial','guard','ashura','glames']
REGIONS=['NTSC','PAL']
def version(k):return FINAL
def load(p):return zlib.decompress(p.read_bytes())
def vram(b,t,count):
    return np.frombuffer(b,'u1',32*count,0x12425+32*t).reshape(-1,2)[:,::-1].tobytes()
def trace(d):
    with (d/'trace.csv').open() as f:return {int(r['frame']):r for r in csv.DictReader(f)}
def read(k,v,rev=None):
    root=Path('build/t266') if rev=='t266e' else Path('build/t265') if rev=='t265k' else ROOT
    if rev=='t268d':root=Path('build/t268')
    if rev=='t267b':root=Path('build/t267')
    if rev in ('t263b','t264d'):
        root=Path('build/t264')
        if rev=='t263b' and k not in ('guard','ashura','desert','life'):root=Path('build/t263')
    if k=='ring' and rev=='t263b':root=Path('build/t266')
    if k=='life' and rev=='t263b':root=Path('build/t265/full')
    return root/((rev or version(k))+'-'+v)/k
def shot(k,t):
    if k=='ashura':return 1340<=t<1404
    if k=='glames':return 1320<=t<1344
    if k=='guard':return 1400<=t<1464 or 448<=t<456
    if k=='roof':return t==772
    if k=='keep':return t==320
    return False
def bank(k,t):
    if k=='glames':return 2
    if k in ('guard','ashura'):return 0
    return 1 if k=='roof' else 2
@lru_cache(None)
def asset(name):return Path(f'game/res/gfx/{name}.bin').read_bytes()
def check_gfx(k,b,r):
    if k=='glames':
        src=asset('glames')[3110:]
        assert vram(b,816,144)==src[:144*32] and vram(b,976,368)==src[144*32:512*32]
        assert (b[0x22528]&62)<<10==0xd000
    if k=='ashura' and int(r['flags'])==16 and int(r['tick'])>0 and int(r['colors'])>10:
        src=asset('iceboss')[2718:]
        assert vram(b,976,492)==src
    if k=='guard' and int(r['flags'])==16 and int(r['tick'])>0 and int(r['colors'])>10:
        data=asset('phase4b2')
        for start,count in [(368,16),(416,32)]:
            assert vram(b,start,count)==data[136+start*32:136+(start+count)*32]
        src=data[-130*128:]
        assert vram(b,448,24)==src[:24*32] and vram(b,976,496)==src[24*32:]
def stats(r):return [int(r[key]) for key in ('colors','width','entries','sprites','pixels')]
def pixels(path):return np.asarray(Image.open(path).convert('RGB'))
def run(v,k):
    prev=read(k,v,'t270h');new=read(k,v)
    aa=trace(prev);bb=trace(new)
    assert aa.keys()==bb.keys(),(v,k,len(aa),len(bb))
    results=[];tiles=set();peak={};bad=[]
    sample={int(p.stem) for p in new.glob('*.gx')}
    assert sample=={int(p.stem) for p in prev.glob('*.gx')}
    for n,r in bb.items():
        old=aa[n]
        assert all(old[x]==r[x] for x in ('width','hp','pose','tick','flags','shadow')),(v,k,n)
        assert int(r['shadow'])==0
        c,width,entries,ns,px=stats(r)
        assert c<=61 and entries<=width//4 and ns<=width//16 and px<=width,(v,k,n,stats(r))
        a,b=old['cram'].split(','),r['cram'].split(',')
        indices=[i for i in range(64) if a[i]!=b[i]]
        assert not indices and old==r,(v,k,n,indices)
        assert all(not int(s,16)&~0xeee for s in b)
        parts=json.loads(r['sat']);orig=json.loads(old['sat'])
        height=240 if k=='roof' and v=='PAL' else 224
        counts=np.zeros((height,2),int)
        if k!="guard":assert orig==parts,(v,k,n)
        shots=[]
        for s,t0 in zip(parts,parts if k=='guard' else orig):
            x,y,w,h,l,t,flip=s
            assert (s[:4],s[5:])==(t0[:4],t0[5:]),(k,v,n,s,t0)
            assert t+w*h<=2048
            if y+h*8>0:counts[max(0,y):y+h*8]+=(1,w*8)
            if shot(k,t) and x+w*8>0 and y+h*8>0 and x<width and y<height:
                assert l in ((0,2) if k=='guard' else (bank(k,t),)),(k,n,s)
                shots.append(s);tiles.add(t)
            else:assert l==t0[4] or shot(k,t)
        assert tuple(counts.max(0))==(ns,px),(v,k,n,counts.max(0))
        diff=outside=''
        if n in sample:
            state=load(new/f'{n}.gx')
            try:check_gfx(k,state,r)
            except AssertionError:bad.append(n)
            before=pixels(prev/f'{n}.png')
            after=pixels(new/f'{n}.png')
            mask=np.any(before!=after,axis=2)
            diff=int(mask.sum())
            outside=diff
            assert not outside,(v,k,n,diff,outside)
        for metric in ('colors','entries','sprites','pixels'):
            if int(r[metric])>peak.get(metric,(0,0))[0]:peak[metric]=(int(r[metric]),n)
        results.append([v,k,version(k),n,r['hp'],r['tick'],r['pose'],int(old['colors']),c,width,entries,ns,px,len(shots),diff,outside])
    assert not bad,(v,k,'VRAM',len(bad),bad[:5],bad[-5:])
    if k=='glames':assert tiles==set(range(1320,1344,4))
    if k=='guard':assert tiles=={448,452,*range(1400,1464,4)}
    if k=='ashura':assert tiles==set(range(1340,1404,4))
    if k=='sword':assert {3,4}<={int(r['pose']) for r in bb.values()}
    print(v,k,len(results),*peak.values(),len(sample),'diff',sum(bool(r[-2]) for r in results),'outside',sum(bool(r[-1]) for r in results),flush=True)
    return results
def write(name,header,rows):
    with (ROOT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def md_report():
    results=[]
    for room in (28,):
        rows=trace(ROOT/'MD'/str(room))
        for n,r in rows.items():
            c,w,e,s,p=stats(r)
            actors=Counter(a[1] for a in json.loads(r['actors']))
            assert c<=61
            results.append([room,n,c,w,e,s,p,int(s>w//16 or p>w),','.join(f'{a:02X}x{actors[a]}' for a in sorted(actors))])
    write('cart.csv','room frame colors width entries sprites pixels overLineLimit actors',results)
    print('MD',len(results),max(results,key=lambda r:r[2])[:3],Counter(r[0] for r in results if r[7]))
if __name__=='__main__':
    md_report()
    rows=[]
    for v in sys.argv[1:] or REGIONS:
        for k in NAMES:rows.extend(run(v,k))
    write('duels.csv','region boss version frame hp tick pose colors270h colors width entries sprites pixels shotPieces changedPixels unexpected',rows)
    print('Total',len(rows),'PNG',sum(r[-1]!='' for r in rows))
    print('outside',[(r[0],r[1],r[3],r[-1]) for r in rows if r[-1]])
