from reference import *
def records(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def key(r):return (r['region'],r['run'],int(r['frame']))
rr=records('vram.csv')
assert len(rr)==len(set(map(key,rr)))==5074
c=Counter(map(key,records('attributes.csv')))
assert all(c[key(r)]==int(r['SAT']) for r in rr)
d=records('columns.csv')
print('VRAM',len(rr),'frames, other words',len(d),'total changed SAT attributes',sum(c.values()))
tally=Counter(map(key,d))
for (v,k,n),count in tally.items():
    if k=='desert':
        assert n==ENTRY[v]-2
        for r in ('t270h',FINAL):
            assert not pixels(read(k,v,r)/f'{n}.png').any()
    else:assert n in (RETRY[k],RETRY[k]-1)
    a,b=[scene(k,v,n+1 if k=='desert' else RETRY[k]+1,r) for r in ('t270h',FINAL)]
    assert vram(a,1536,512)==vram(b,1536,512)
    assert all(0xbc00<=int(x['addressHex'],16)<0xf000 for x in d if key(x)==(v,k,n))
print('Temporary plane words',tally)
