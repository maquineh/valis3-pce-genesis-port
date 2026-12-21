"""STG2A coast and waterfall patrols. Replay terrain checks in $852D until a complete cycle repeats."""
import struct
from pack_stage_state import ROOT,OUT,STEM,load,component_pixels,pack_sprite
from probe_phase2 import capture
from probe_castle_actors import call,snapshot,write_work,write_u16

SITES=((13,3,0),(15,6,0),(17,7,0),(19,8,1),(25,10,0),(27,10,0))


FALLS=((31,0,9),(37,0,6))

def patrol(record,x,y):
    e=capture((344,int(record>=28),x,y))
    for i in range(24):
        write_work(e,0x23d9+i,0)
    e.mem[0x103c3c]=0x60
    e.cpu.x=9
    e.cpu.y=record
    assert e.read(0xa9dc+record)==68
    call(e,0x56d2)
    start=e.read(0xa980+record)*16+8
    write_u16(e,0x2568,0x2581,start*16)
    write_u16(e,0x2536,0x254f,224*16)
    for t in range(6000):
        write_work(e,0x22d0,t&255)
        call(e,0x584d)
        a=snapshot(e,9)
        yield (a['x_pixels'],a['y_pixels'],a['current_frame'])


def generate(sites=SITES,out=OUT):
    source=load(ROOT/(STEM+'.mc0'))
    data=bytearray()
    for pattern in (544,546,548,550):
        pix=component_pixels(source['VRAM'],[(0,0,pattern,0)],16,16)
        data.extend(pack_sprite(pix))
    assert len(data)==512
    header=bytearray()
    for site in sites:
        path=[]
        seen={}
        for x,y,pose in patrol(*site):
            path.append((x,y))
            if len(path)<128:
                continue
            key=tuple(path[-96:])
            if key in seen:
                loop=seen[key]
                path=path[:-96]
                break
            seen[key]=len(path)-96
        else:
            raise ValueError(site)
        print(site,len(path),loop,flush=True)
        anchor=int(path[0][1])-512 if sites==FALLS else round(path[0][0])
        header.extend(struct.pack('>4H',anchor,len(data)//2,len(path),loop))
        for x,y in path:
            data.extend(struct.pack('>HH',int(x),int(y)))
    name='falls_storm.bin' if sites==FALLS else 'coast_storm.bin'
    (out/name).write_bytes(header+data)


if __name__=='__main__':
    generate()
    generate(FALLS)
