"""Classify all changed VRAM words, active and inactive, in the three original runs."""
from reference import *
def words(g):return np.frombuffer(g,'<u2',32768,0x12425)
if __name__=='__main__':
    rows=[];other=[];satrows=[];pointers=[]
    for v in REGIONS:
        for k in ('life','ring','desert'):
            old,new=[read(k,v,r) for r in ('t270h',FINAL)]
            for n in trace(new):
                a,b=(load(p/f'{n}.gx') for p in (old,new))
                x,y=words(a),words(b)
                ids=np.flatnonzero(x!=y)
                # Exactly one additional word had been written before GX sampled
                # the disabled PAL entry. The next write address advances by 128.
                if (v,k,n) in [('PAL','desert',9580),('PAL','desert',9595)]:
                    ptr=[struct.unpack_from('<H',q,0x22545)[0] for q in (a,b)]
                    assert a[0x22425:0x22545]==b[0x22425:0x22545] and a[0x22547:0x22550]==b[0x22547:0x22550]
                    assert not a[0x22526]&0x40 and all(not pixels(p/f'{n}.png').any() for p in (old,new))
                    assert list(sat(a))==list(sat(b)) and cram(a)==cram(b)
                    x1,y1=(load(p/f'{n+1}.gx') for p in (old,new))
                    assert x1[0x12425:0x22550]==y1[0x12425:0x22550]
                    pointers.append([v,k,n,*(f'{a0:04X}' for a0 in ptr),a[0x22534],len(ids),0,0])
                if (v,k,n)==('PAL','desert',9580):
                    assert not len(ids) and ptr==[0x73ce,0x73d2] and a[0x22534]==2
                elif (v,k,n)==('PAL','desert',9595):
                    assert list(ids)==[0xcd84//2]
                    loc=0xcd84//2
                    off=136+640*32+2*(2*28+27)
                    assert x[loc]==0 and y[loc]==struct.unpack_from('>H',asset('phase4b2'),off)[0]==0x2160
                    assert ptr==[0xcd84,0xce04]
                    assert a[0x22534]==b[0x22534]==128
                    assert a[0x22526]==b[0x22526]==0x24
                    print('PAL 9595 disabled, A[2,27] $CD84 = $2160, next address $CE04')
                else:
                    assert not len(ids),(v,k,n,len(ids))
                    assert a[0x22425:0x22550]==b[0x22425:0x22550],(v,k,n,'registers')
                satcount=0
                for i in ids:
                    addr=int(i)*2
                    q,z=int(x[i]),int(y[i])
                    if 0xb800<=addr<0xba00:
                        assert addr%8==4 and q^z==0x4000 and ((q&2047) in (448,452) or 1400<=q&2047<1464)
                        satrows.append([v,k,n,(addr-0xb800)//8,f'{q:04X}',f'{z:04X}'])
                        satcount+=1
                    else:other.append([v,k,n,f'{addr:04X}',f'{q:04X}',f'{z:04X}'])
                rows.append([v,k,n,len(ids),satcount,len(ids)-satcount])
    assert other==[['PAL','desert',9595,'CD84','0000','2160']] and not satrows
    assert len(pointers)==2
    write('vdp-entry.csv','region run frame addr270h addr271f increment vramWords litPixels diffVDPnext',pointers)
    write('vram.csv','region run frame alteredWords SAT other',rows)
    write('attributes.csv','region run frame entry attr270h attr271',satrows)
    write('columns.csv','region run frame addressHex t270h final',other)
    import check_maps

