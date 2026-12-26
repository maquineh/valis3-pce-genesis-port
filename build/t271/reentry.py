"""Controller continuations beyond the original retry captures."""
from reference import *
rows=[]
for v in REGIONS:
    for k,start in RETRY.items():
        pa,pb=[ROOT/'reentry'/f'{r}-{v}'/k for r in ('t270h',FINAL)]
        a,b=map(trace,(pa,pb))
        assert a==b
        route=trace(read(k,v))
        assert all(b[i]==r for i,r in route.items())
        counts=[]
        for n in range(start,max(b)+1):
            ch.guard(a[n],b[n],k,n)
            assert all(a[n][key]==b[n][key] for key in a[n] if key!='cram')
            if n>start:assert ch.palette(b[n])[32:48]==ch.pce
            assert np.array_equal(pixels(pa/f'{n}.png'),pixels(pb/f'{n}.png'))
            pieces=sum(l==2 and x+w*8>0 and x<256 and y+h*8>0 and y<224 for x,y,w,h,l,t,flip in json.loads(b[n]['sat']))
            if pieces:counts.append((n,pieces))
            rows.append([v,k,n,b[n]['player_x'],pieces,b[n]['colors'],0,0])
        assert counts
        print(v,k,'return, first enemy, samples, end',start,counts[0],len(counts),max(b))
write('reentry.csv','region run frame playerX desertPieces colors differentPixels wrongActorWords',rows)
