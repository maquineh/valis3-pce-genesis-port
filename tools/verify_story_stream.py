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


def compare_ending(directory, captures, scene='ending'):
    """Decode every captured sample including the city hardware pan."""
    from capture_pce_story import CHAPTERS
    from pack_pce_story import source_cells
    for start,stop,track in CHAPTERS[scene]:
        stream=iter(frames(directory/f'story{track:02}.bin',True))
        event=next(stream)
        count=peak=0
        for n in range(start,stop,6):
            if event and event[0]==n-start:
                _,pal,lines,tiles,_=event
                colors=np.frombuffer(pal,'>u2').copy()
                shift=int(colors[0])
                assert shift<8 and (track in (14,20) or not shift)
                colors[0]=0
                colors=(colors>>1&7)+(colors>>5&7)*8+(colors>>9&7)*64
                raw=np.frombuffer(b''.join(tiles),'u1')
                idx=np.stack((raw>>4,raw&15),axis=1).reshape(896,64)
                img=colors[idx+16*lines[:,None]]
                if shift:
                    raster=img.reshape(28,32,8,8).transpose(0,2,1,3).reshape(224,256)
                    img=np.roll(raster,shift,axis=1).reshape(28,8,32,8).transpose(0,2,1,3).reshape(896,64)
                peak=max(peak,len(np.unique(img)))
                count+=1
                event=next(stream,None)
            ref=source_cells(captures/f'{n:05}.z')
            # Mixed 8x8 tiles in the Act 4 flash exceed four exact palettes.
            limit=23 if track==17 and 274<=n<=388 else 0
            error=np.count_nonzero(img!=ref)
            assert error<=limit,(track,n,error)
        assert event is None and peak<=61
        print(track,count,'updates, peak',peak)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--ending-captures',type=Path)
    for i in (2,3,4):
        parser.add_argument(f'--act{i}-captures',type=Path)
    args=parser.parse_args()
    for i in (2,3,4):
        captures=getattr(args,f'act{i}_captures')
        if captures:
            compare_ending(args.directory,captures,f'act{i}')
    if args.ending_captures:
        compare_ending(args.directory,args.ending_captures)
    for path in sorted(args.directory.glob('story??.bin')):
        if args.output:
            dest=args.output/path.name
            assert dest.resolve()!=path.resolve()
            track,duration=struct.unpack_from('>HH',path.read_bytes())
            encode(frames(path,False),duration,track,dest)
            assert signature(path,False)==signature(dest,True)
        else:
            print(path.name,*signature(path,True))
