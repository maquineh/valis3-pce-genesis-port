"""Independent, controller-only STAGE4B3 check. Run after twice.py, paired by revision."""
from reader import *
from memory import StateCheck
from collections import Counter
import itertools
data=asset('phase4b2')
art=data[-16640:]
actor=data[37836:37836+19200]
assert int.from_bytes(data[37832:37834],'big')==9600
assert struct.unpack_from('>HHH',data)==(1536,584,2)
assert struct.unpack_from('>HH',data,37832)==(9600,5)
assert struct.unpack_from('>HBB',data,58698)==(1480,120,4)
maps=np.frombuffer(data,'>u2',304*28,136+640*32).reshape(304,28)
locked=np.frombuffer(data,'>u2',96,136+400*32).reshape(3,32)
def decode(a):
    m=np.frombuffer(a,'u1').reshape(-1,8,4)
    return np.stack([m>>4,m&15],axis=-1).reshape(-1,8,8)
pal0=struct.unpack_from('>64H',data,8)
def palat(t):return struct.unpack_from('>16H',data,136+t*32)
def line(p):return tuple(p)
def expected_palette(phase,bank):
    if not phase:return pal0
    sky=palat([406,396,398][bank])
    actorline=[ch.pce,ch.norm,ch.red][bank]
    return sky+palat(407)+actorline+pal0[48:]
def pattern(c):
    return ((c>>1&7)*17//4<<11)|((c>>5&7)*17//2<<5)|((c>>9&7)*17//4)
def surface(m):
    assert not (m&0x1800).any()
    ix=decode(data[136:136+640*32])[m&2047]
    assert not ((m&0x8000)!=0).any()
    return np.where(ix,ix+((m>>9)&48)[:,:,None,None],0).transpose(1,2,0,3).reshape(224,-1)
front=surface(maps[:192])
rear=surface(maps[192:])
modified=maps[192:].copy()
modified[80:112,9:12]=locked.T
special=surface(modified)
@lru_cache(100)
def lut(p):return pattern(np.array(p,dtype='u2'))
def native_video(g,p,cam,sky,ps):
    # Full unscrolled asset planes, independent of the hardware rings.
    a=front[:,cam:cam+256]
    b=(special if sky else rear)[:,cam//2:cam//2+256]
    screen=np.where(a,a,b)
    mem=np.frombuffer(g,'u1',1472*32,0x12425).reshape(-1,2)[:,::-1].reshape(1472,8,4)
    for x,y,w,h,l,t,f in reversed(ps):
        x0,y0=max(0,x),max(0,y)
        x1,y1=min(256,x+8*w),min(224,y+8*h)
        if x1<=x0 or y1<=y0:continue
        assert t+w*h<=1472
        tile=mem[t:t+w*h]
        idx=np.stack([tile>>4,tile&15],axis=-1).reshape(w,h,8,8).transpose(1,2,0,3).reshape(8*h,8*w)
        idx=idx[::-1 if f&2 else 1,::-1 if f&1 else 1][y0-y:y1-y,x0-x:x1-x]
        view=screen[y0:y1,x0:x1]
        np.copyto(view,16*l+idx,where=idx>0)
    return lut(p)[screen]
def bits(r,key):return bytes.fromhex(r[key])
def ages(r):return list(zip(bits(r,'rising')[::2],bits(r,'rising')[1::2]))
def readmap(g,base):return np.frombuffer(g,'<u2',2048,0x12425+base).reshape(32,64)[:28].T
def shotpieces(r):
    pieces=[]
    # The low bolt uses two base sprites too. Its first tick is 66.
    if r['shot']==14 and bits(r,'bolts')[0]:
        x=160-(r['tick']-66)
        t=412 if (r['tick']>>1)&1 else 408
        pieces.extend([(x,160,1,t),(x+16,160,1,t)])
    for x,age in ages(r):
        if not age:continue
        if age<32:
            alt=((age-1)//2)&1
            pieces.extend([(x-8,160,1,408 if alt else 412),(x-8,160,0,468 if alt else 460)])
        else:pieces.append((x-9,168-2*(age-32),2 if r['bank'] else 0,448+4*(((age-32)//2)&1)))
    # ice_frame rejects a whole 16x16 piece once its last pixel has left.
    return sorted(q for q in pieces if -16<q[0]<256 and -16<q[1]<224)
def stamp(rev,v):
    with Path(f'build/stg1a-rooftops-20261212/{rev}-{v}/valis3.iso').open('rb') as f:
        f.seek(32912)
        return np.frombuffer(f.read(80),'u1').reshape(-1,2)[:,::-1].tobytes()
def times(d):
    with (d/'trace.csv').open() as f:rs=list(csv.DictReader(f))
    locks=[int(r['n']) for r in rs if r['load']=='1']
    deaths=[int(r['n']) for r in rs if r['timer']=='45']
    returns=[n+46 for n in deaths]
    assert len(locks)==len(deaths)==2
    return locks,deaths,returns
def inspect(v,k,tag,rev,suffix,compare=True):
    d=ROOT/tag/f'{rev}-{v}'/k
    baseline=ROOT/tag/f't270h-{v}'/k
    locks,deaths,returns=times(d)
    end=returns[-1]+390
    first=k.split('-')[0]
    assert deaths[0]=={'red':10897,'10787':10797,'10789':10799,'ring':10627,'life':10495,'ice':10897}[first]
    assert locks[0]==10378
    start=ENTRY[v]
    ref=records(baseline) if compare else None
    iso=stamp(rev,v)
    prev_iso=stamp('t270h',v)
    issues=Counter(); examples={};frames=[];dma=[];events=[];points=[];routes=[]
    def test(result,kind,detail=None):
        if not result:
            issues[kind]+=1
            if kind not in examples:
                examples[kind]=(n,detail)
                print('ERROR',kind,n,detail,flush=True)
    def add(label,value=''):
        events.append([v,k,n,label,r['lives'],r['hp'],r['boss'],r['tick'],r['pose'],r['x'],r['flash'],r['ticks'],r['bank'],r['rising'],r['bolts'],r['swords'],r['mana'],r['magic'],colors,value])
    peak=Counter();last=None; prevg=None;stable=None
    firstenemy=[None,None];red_until=-1;hits=[];last_hp=120;flags=None
    visb=None;oldsky=None
    src=Path(f'build/stg1a-rooftops-20261212/{rev}-{v}/build/stage4b3.mmd.elf.sym')
    pos=next(int(s.split()[0],16) for s in src.read_text().splitlines() if s.endswith(' phase4_room'))+len(data)-16640
    state=StateCheck(v,k,rev)
    fixes=[];beforefix=None
    assert pos==state.src+61210 and pos>>17==(pos+16639)>>17
    assert all(s>>17==(s+size-1)>>17 for s,size in [(state.src+37836,6144),(state.src+43980,6144),(state.src+50124,6912)])
    for j,(r,g,m) in enumerate(records(d)):
        n=r['n']
        assert n==start+j
        p=tuple(cram(g));ps=list(sat(g))
        x,y=hscroll(g)
        colors=r['colors']
        cam=r['camera']
        reload=n in returns
        arena=bool(r['ice'])
        sky=arena and r['load']>1
        count=sum(n>=t for t in returns)
        nd=0 if n<returns[0] else 1
        death=deaths[nd]
        if compare:
            old,b,q=next(ref)
            targetframe=v=='PAL' and k=='ring-ring' and n==12019
            if targetframe:
                assert old['colors']==23 and r['colors']==16 and r==dict(old,colors=16)
            else:test(r==old,'trace')
            test(g[0x12425:0x22425]==b[0x12425:0x22425],'VRAM')
            test(g[0x22425:0x22550]==b[0x22425:0x22550],'CRAM-regs')
            # GX stores the complete 64 KiB 68000 work RAM at +0x10.
            # Split out the ISO 9660 descriptor and check each against its own ISO.
            state.compare(b,g,n,arena)
            test(g[0x7ea0:0x7ef0]==iso and b[0x7ea0:0x7ef0]==prev_iso,'ISO-date')
            test(ps==list(sat(b)) and p==tuple(cram(b)),'SAT-CRAM')
            if targetframe:
                # Evaluate the stale sprite on the *new* VRAM with the original line-2 inks.
                assert (151,36,2,2,2,452,0) in list(sat(prevg))
                assert (160,98) in ages(last)
                idx=tile(b,452)[4]
                assert int(np.count_nonzero(idx))==13
                x0=151
                oldexpected=m.copy()
                for x1 in np.flatnonzero(idx):
                    xx=int(x1)+x0; yy=40
                    oldexpected[yy,xx]=lut(p)[32+idx[x1]]
                    fixes.append([v,k,n,xx,yy,452,int(idx[x1]),bytes(rawrgb(q)[yy,xx]).hex(),bytes(rawrgb(m)[yy,xx]).hex()])
                assert np.array_equal(q,oldexpected) and (m!=q).sum()==13
                beforefix=q.copy()
            else:test(np.array_equal(m,q),'RGB-reference',int((m!=q).sum()))
        if last and not reload and n-1 not in returns:
            hp=last['hp']
            hearts=[q[:5] for q in ps if q[5]==688 and live(q)]
            test(hearts==[(224+8*i,8,1,1,3) for i in range((hp+7)//8)],'HP-display',(hp,hearts))
            bosshearts=[q[:5] for q in ps if q[5]==959 and live(q)]
            gauge=last['boss'] if last['ice'] and last['load']==16 else 0
            test(bosshearts==[(8+8*i,8,1,1,3) for i in range((gauge+11)//12)],'boss-display',(gauge,bosshearts))
        test(r['lives']==3-count and r['campHP']==r['hp'],'campaign')
        test((not arena or r['ice']==2) and not any(r[k] for k in ('iceLoad','iceTick','icePose','iceClear','icePage')),'ice-state')
        test((x,y)==((-1280,-640) if reload else (-cam,-(cam//2))),'HScroll',(cam,x,y))
        test(not g[0x22531]&9 and (g[0x2252a]&127)<<9==0xb800,'VDP')
        test(all((c&~0xeee)==0 for c in p) and p[0]==0,'CRAM-format')
        test(max(t+w*h for _,_,w,h,l,t,f in ps)<=1472,'VRAM-limit')
        lines=np.zeros((224,2),int)
        for xx,yy,w,h,l,t,f in ps:
            if yy+8*h>0:lines[max(0,yy):yy+8*h]+=(1,w*8)
        ns,px=lines.max(0)
        test(ns<=16 and px<=256 and len(ps)<=64 and colors<=61,'budget')
        for metric,val in [('colors',colors),('sprites',ns),('pixels',px),('entries',len(ps))]:
            if val>peak[metric]:peak[metric]=val;peak[metric+'N']=n
        if arena and colors>peak['fight']:peak['fight']=colors;peak['fightN']=n
        if n in locks:
            add('lock')
            test((r['seed'],r['x'],cam,r['zone'],r['guardX'],r['boss'])==(0x7a16,1400,1280,1280,200,120),'lock')
            test(not any(r[field] for field in 'clear shot pose flash ticks bank pending tick alive'.split()),'init')
            test(not any(age for _,age in ages(r)) and not any(bits(r,'bolts')+bits(r,'sand')+bits(r,'swords')[1::3]),'retired')
            last_hp=120;hits=[]
        if arena:
            delta=n-locks[nd]
            test(r['pending']==int(r['bank']!=last['bank']),'pending')
            test(r['load']==min(delta+1,16) and r['alive']==int(delta>=15),'load')
            test(r['tick']==max(0,min(n,death)-locks[nd]-15)%753,'clock')
            test(r['zone']==cam==1280 and not r['clear'],'locked')
            test(vram(g,448,24)==art[:768],'tops')
            if delta<16:
                test(r['bank']==r['pending']==int(delta==15),'arming')
                i=delta
                dst=976+i*31
                if not i:dma.append([v,k,n,nd+1,0,448,24,hex(pos)])
                source=pos+768+i*992
                dma.append([v,k,n,nd+1,i+1,dst,31,hex(source)])
                test(source>>17==(source+991)>>17 and dst+31<=1472,'source')
                test(vram(g,dst+31,1472-dst-31)==vram(prevg,dst+31,1472-dst-31),'dma-tail')
                test(not any(ch.body(q) for q in ps),'early-boss')
            size=r['load']*31
            test(vram(g,976,size)==art[768:768+size*32],'dma-body')
            if delta>=16:
                test(any(ch.body(q) for q in ps),'body')
                active=[(u,w,l,t) for u,w,_,_,l,t,_ in ps if t in (408,412,448,452,460,468)]
                test(sorted(active)==shotpieces(last),'rising',(active,shotpieces(last)))
                test(all(0<=age<=128 and (not age or 16<=xx<=208 and not xx%16) for xx,age in ages(r)),'age')
                if n<=death:
                    for (ax,aa),(bx,ba) in zip(ages(last),ages(r)):
                        test(not ba or ba==1 and (r['tick']-375)%16==0 or aa and bx==ax and ba==aa+1,'step-age',(ax,aa,bx,ba))
                test(all(q[4]==(2 if last['bank'] else 0) for q in ps if ch.shot(q)),'attack-line')
                bolt=bool(bits(last,'bolts')[0])
                dx=176-(last['tick']-(66 if last['shot']==14 else 215))
                tile0=1400+((last['tick']>>1)&3)*16
                sy=160 if last['shot']==14 else 112
                expected_ring=[(dx-16+16*(j%2),sy+16*(j//2),tile0+4*j) for j in range(2 if last['shot']==14 else 4) if bolt and dx-16+16*(j%2)>-16]
                test(sorted((a,b,t) for a,b,_,_,_,t,_ in ps if 1400<=t<1464)==sorted(expected_ring),'ring')
            if r['boss']<last_hp:
                hits.append(n);add('hit',last_hp-r['boss'])
            last_hp=r['boss']
            red=any(h+2<=n<=h+7 for h in hits)
            test((p[32:48]==ch.red)==red,'red')
            if delta>=16:
                test(last['bank']==(2 if red else int(bool(0x37>>last['pose']&1))),'pose-color')
            if n==death:
                add('death')
                test(last['hp']>0 and not r['hp'] and r['timer']==45,'death')
            if n>=death:
                test(r['dead'] and r['timer']==death+45-n and not r['hp'],'freeze-timer')
                if n>death:
                    test(r['rising']==last['rising'] and r['bolts']==last['bolts'] and r['flash']==last['flash'],'frozen')
                    test(not any(q[5]==688 and live(q) for q in ps),'hearts')
                if n==death+14:stable=(ps,p,m)
                if n>=death+14:
                    test(ps==stable[0] and p==stable[1] and np.array_equal(m,stable[2]),'last32')
        if not reload:
            bank=last['bank'] if last and sky else 0
            want=expected_palette(sky,bank)
            test(p==want,'CRAM',[(i,hex(z),hex(p[i])) for i,z in enumerate(want) if p[i]!=z][:5])
            a=cam//8;b=cam//16
            fa=np.arange(a,min(a+33,192));fb=np.arange(b,min(b+33,112))
            test(np.array_equal(readmap(g,0xc000)[fa%64],maps[fa]),'plane-A')
            plane=readmap(g,0xe000)
            test(np.array_equal(plane[fb%64],(modified if sky else maps[192:])[fb]),'plane-B')
            if n==locks[0]:visb=maps[192+80:192+112,9:12].copy()
            if visb is not None:
                if sky:visb=locked.T.copy()
                if n-1 in returns:visb=np.concatenate([maps[208:225,9:12],maps[289:304,9:12]])
                for col in fb:
                    if 16<=col%64<48:visb[col%64-16]=(modified if sky else maps[192:])[col,9:12]
                test(np.array_equal(plane[16:48,9:12],visb),'B16..47')
            wantm=native_video(g,p,cam,sky,ps)
            diff=m!=wantm
        else:
            current=rawrgb(m)
            diff=(current!=fixed(v,0)).any(2)
            edge=list(map(int,np.argwhere(m>0)[0]))
            test(tuple(edge)==EDGE[v],'edge',edge)
            test(p[16:]==tuple(cram(prevg))[16:] and p[:16]==pal0[:16],'split')
            add('retry',str(edge))
        if not arena:
            for t,l,off in [(448,192,0),(762,192,192),(976,216,384)]:
                test(vram(g,t,l)==actor[off*32:(off+l)*32],'desert-art',t)
            if count:
                dt=n-returns[count-1]
                test(r['load']==16 and not any(r[key] for key in ('bank','pending','ticks','flash','shot') if key!='shot'),'reset')
                test((r['mana'],r['power'],r['speed'],r['magic'])==(0,1,0,255),'items')
                if dt<2:
                    test(struct.unpack_from('<H',g,0x12425+0xb802)[0]==0,'link')
                    test(len(ps)==1 and not ns and ps[0][:4]==(-128,-128,1,1),'SAT-cut')
                    test(not any(bits(r,'bolts')+bits(r,'swords')[::3]+bits(r,'sand')),'projectiles')
                    test(r['hp']==24 and r['inv']==89 and r['flags']==last['flags'],'life')
                    if dt==1:
                        add('room')
                        test(np.array_equal(rawrgb(m),fixed(v,1)),'room')
                if dt==2:
                    add('Yuko')
                    test(sum(q[5]==688 and live(q) for q in ps)==3 and ps[0][4]==3 and live(ps[0]),'HUD')
                if dt>1 and any(q[4]==2 and live(q) for q in ps) and firstenemy[count-1] is None:
                    firstenemy[count-1]=n
                    add('enemy')
        wrong=int(diff.sum())
        if wrong:
            test(False,'RGB-model',bounds(diff))
            for yy,xx in np.argwhere(diff)[:32]:
                points.append([v,k,n,int(xx),int(yy),bytes(rawrgb(m)[yy,xx]).hex(),bytes((fixed(v,0) if reload else rawrgb(wantm))[yy,xx]).hex()])
        frames.append([n,colors,len(ps),ns,px,x,y,r['bank'],r['pending'],r['load'],r['tick'],r['lives'],r['hp'],wrong])
        last=r;prevg=g
    assert n==end and all(firstenemy)
    if compare:assert next(ref,None) is None
    assert len(fixes)==(13 if v=='PAL' and k=='ring-ring' else 0)
    print(v,k,locks,deaths,returns,firstenemy,'peaks',dict(peak),'errors',issues,flush=True)
    out=d/suffix
    out.mkdir()
    counts=state.dump(out)
    if fixes:
        with (out/'changes.csv').open('x',newline='') as fp:
            w=csv.writer(fp);w.writerow('region route frame x y tile index rgb270h rgb271f'.split());w.writerows(fixes)
        Image.fromarray(rawrgb(beforefix)).save(out/'before.png')
    for name,cols,rows in [('audit','frame colors entries sprites pixels hscrollA hscrollB bank pending load tick lives hp residual',frames),('events','region route frame event lives hp boss tick pose x flash ticks bank rising bolts swords mana magic colors detail',events),('dma','region route frame attempt step tile count sourceHex',dma),('differences','region route frame x y actual expected',points)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(cols.split());w.writerows(rows)
    (out/'metrics.json').write_text(json.dumps(dict(errors=issues,peak={k:int(a) for k,a in peak.items()},locks=locks,deaths=deaths,returns=returns,firstenemy=firstenemy,frames=len(frames),paired=compare),indent=1))
    return issues
if __name__=='__main__':
    v,k,tag,rev,suffix=sys.argv[1:]
    assert not inspect(v,k,tag,rev,suffix,rev!='t270h')
