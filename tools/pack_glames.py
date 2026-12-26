"""Pack STG5A boss pose lists from the alternate VRAM bank."""
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,pce_color_to_md
from render_pce_state import word,decode_sprite
import numpy as np
import struct


def generate(out=OUT):
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),664,40)
    cd=bytes(0xa000)+block[:0x6000]
    vram=bytes(8192)+block[0x6000:]
    vram=vram[0x4000:]+bytes(0x4000)
    tiles=[]
    lists=[]
    for k in range(100,119):
        ptr=word(cd,0xa7e4+2*k)
        parts=[]
        for n in range(cd[ptr]):
            flags,y,x,pattern=struct.unpack_from('<BbbH',cd,ptr+1+n*5)
            pix=np.array(decode_sprite(vram,pattern,flags<<8,high_byte_first=True),dtype='u1')
            # USA room 24, SAT line 1 (the duel loads it on line 2).
            # Retain the STG5A masks, offsets, tile sharing and animation.
            if k in (114,115):
                ink={9:5,10:11,11:9,15:15}  # $6A, tiles 1309/1311
            elif k==116:
                ink={5:12,12:14,13:11,14:10,15:15}  # $68, tile 1315
            elif k>=117:
                ink={1:1,2:3,3:5,4:4,5:13,15:15}  # $69, tiles 1319/1323
            if k>=114:
                assert set(np.unique(pix)) <= {0,*ink}
                pix=np.array([ink.get(i,0) for i in range(16)],dtype='u1')[pix]
                if k>=117:
                    # The tip has two extra shades on MD. Both frames
                    # share the same nine pixels after horizontal flip.
                    head=pix[:3,:5]
                    edge=pix[2:5,:3]
                    edge[edge==4]=6
                    head[head==3]=4
            for j in range(0,len(pix),16):
                for i in range(0,pix.shape[1],16):
                    sub=pix[j:j+16,i:i+16]
                    if not sub.any():
                        continue
                    packed=(sub[:,::2]*16+sub[:,1::2]).reshape(2,8,2,4).transpose(2,0,1,3).tobytes()
                    if packed not in tiles:
                        tiles.append(packed)
                    idx=tiles.index(packed)
                    tile=816+4*idx+(16 if idx>=36 else 0)
                    parts.append(struct.pack('>bbH',x+i,y+j,tile))
        assert len(parts)<=40
        lists.append(struct.pack('>H',len(parts))+b''.join(parts).ljust(160,b'\0'))
    print(len(tiles),[v[1] for v in lists])
    assert 832+len(tiles)*4<=1344
    palette=[pce_color_to_md(int(v)) for v in np.frombuffer(block[1156:1188],'<u2')]
    # Sequence records are indexed from the tail. FF holds the last pose.
    timing=bytearray()
    for pointer,length in [(0xa7ac,48),(0xa7b0,75),(0xa7ae,45),(0xa7b4,45)]:
        ptr=word(cd,pointer)
        start=len(timing)
        for i in reversed(range(cd[ptr])):
            duration,pose=cd[ptr+1+2*i:ptr+3+2*i]
            if duration!=255:
                assert 100<=pose<=113
                timing.extend([pose-100]*duration)
        assert len(timing)-start==length
    (out/'glames.bin').write_bytes(struct.pack('>16H',*palette)+b''.join(lists)
        +b''.join(tiles).ljust(128*128,b'\0')+timing+b'\0')


if __name__=='__main__':
    generate()
