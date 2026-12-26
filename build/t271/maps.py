"""Classify all changed VRAM words, active and inactive, in the three original runs."""
from reference import *
def words(g):return np.frombuffer(g,'<u2',32768,0x12425)
if __name__=='__main__':
    rows=[];other=[];satrows=[]
    for v in REGIONS:
        for k in ('life','ring','desert'):
            old,new=[read(k,v,r) for r in ('t270h',FINAL)]
            for n in trace(new):
                a,b=(load(p/f'{n}.gx') for p in (old,new))
                x,y=words(a),words(b)
                ids=np.flatnonzero(x!=y)
                assert not len(ids),(v,k,n,len(ids))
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
    write('vram.csv','region run frame alteredWords SAT other',rows)
    write('attributes.csv','region run frame entry attr270h attr271',satrows)
    write('columns.csv','region run frame addressHex t270h final',other)
    import check_maps

