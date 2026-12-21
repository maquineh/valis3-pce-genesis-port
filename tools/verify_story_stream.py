"""Validate story streams and optionally transcode a legacy set without the RGB captures."""
import argparse
import hashlib
import numpy as np
from pack_pce_story import encode

import struct
from pathlib import Path
import lz4.block
def records(path):
    data=path.read_bytes()
    pos=6
    extra=path.with_suffix('.ext')
    if extra.exists():
        data+=extra.read_bytes()
    history=bytearray()
    while True:
        tick,n=struct.unpack_from('>HH',data,pos)
        pos+=4
        if not n:
            assert tick == struct.unpack_from('>H',data,2)[0] and pos==len(data)
            break
        if n==65535:
            pos+=2
            continue
        commands=[]
        for _ in range(n):
            size,raw=struct.unpack_from('>HH',data,pos)
            pos+=4
            if len(history)+raw>48128:
                del history[:-16384]
            buf=lz4.block.decompress(data[pos:pos+size],uncompressed_size=raw,dict=bytes(history))
            history.extend(buf)
            pos+=size+(size&1)
            off=0
            while off<len(buf):
                addr,count=struct.unpack_from('>HH',buf,off)
                off+=4
                commands.append((addr,buf[off:off+count*2]))
                off+=count*2
        yield tick,commands


def frames(path, check):
    vram=bytearray(65536)
    name_table=np.frombuffer(vram,'>u2',896,0xc000)
    palette=None
    for tick,commands in records(path):
        live=set(name_table & 2047)
        for addr,buf in commands:
            if addr==0xffff:
                assert len(buf)==128
                palette=buf
            else:
                if addr<0xc000:
                    assert addr+len(buf)<=1280*32
                    if check:
                        dirty=set(range(addr//32,(addr+len(buf)+31)//32))
                        assert not live & dirty, (path,tick,live & dirty)
                else:
                    assert addr+len(buf)<=0xc700
                vram[addr:addr+len(buf)]=buf
        assert palette and max(name_table & 2047)<1280
        tiles=[bytes(vram[i:i+32]) for i in (name_table & 2047).astype(int)*32]
        yield tick,palette,name_table>>13,tiles,0


def signature(path, check):
    digest=hashlib.sha256()
    count=0
    for tick,palette,lines,tiles,_ in frames(path,check):
        digest.update(struct.pack('>H',tick)+palette+lines.astype('u1').tobytes()+b''.join(tiles))
        count+=1
    return count,digest.hexdigest()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    for path in sorted(args.directory.glob('story??.bin')):
        if args.output:
            dest=args.output/path.name
            assert dest.resolve()!=path.resolve()
            track,duration=struct.unpack_from('>HH',path.read_bytes())
            encode(frames(path,False),duration,track,dest)
            assert signature(path,False)==signature(dest,True)
        else:
            print(path.name,*signature(path,True))
