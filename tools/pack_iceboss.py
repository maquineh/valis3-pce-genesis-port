"""Pack STG4C boss pose lists from the alternate VRAM bank."""
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors
from render_pce_state import word,decode_sprite
import numpy as np
import struct


def alternate_frames(block,frames,base=976,*,ashura=False):
    cd=bytes(0xa000)+block[:0x6000]
    vram=bytes(8192)+block[0x6000:]
    vram=vram[0x4000:]+bytes(0x4000)
    tiles=[]
    lists=[]
    for k in frames:
        ptr=word(cd,0xa7e4+2*k)
        parts=[]
        for n in range(cd[ptr]):
            flags,y,x,pattern=struct.unpack_from('<BbbH',cd,ptr+1+n*5)
            pix=np.array(decode_sprite(vram,pattern,flags<<8,high_byte_first=True),dtype='u1')
            if ashura and 82<=k<=85:
                # MD $52, room 29. Match line 3 on the ice scenery's
                # line 0 without coupling the blue blades to the hit flash.
                ink={1:8,2:7,3:6,4:5,5:4,6:3,7:2,9:3,10:10,11:11,12:12,15:4}
                assert set(np.unique(pix)) <= {0,*ink}
                pix=np.array([ink.get(i,0) for i in range(16)],dtype='u1')[pix]
            for j in range(0,len(pix),16):
                for i in range(0,pix.shape[1],16):
                    sub=pix[j:j+16,i:i+16]
                    if not sub.any():
                        continue
                    packed=(sub[:,::2]*16+sub[:,1::2]).reshape(2,8,2,4).transpose(2,0,1,3).tobytes()
                    if packed not in tiles:
                        tiles.append(packed)
                    idx=tiles.index(packed)
                    tile=base+4*idx
                    parts.append(struct.pack('>bbH',x+i,y+j,tile))
        assert len(parts)<=28
        lists.append(struct.pack('>H',len(parts))+b''.join(parts).ljust(112,b'\0'))
    return lists,tiles


def generate(out=OUT):
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),624,40)
    cd=bytes(0xa000)+block[:0x6000]
    lists,tiles=alternate_frames(block,range(69,91),ashura=True)
    print(len(tiles),[v[1] for v in lists])
    assert len(tiles)*4<=492 and 976+492<=1472
    timing=bytearray()
    for pointer,length in [(0xa790,46),(0xa794,23),(0xa798,25),(0xa79a,50),(0xa79c,50),(0xa79e,16)]:
        ptr=word(cd,pointer)
        start=len(timing)
        for i in reversed(range(cd[ptr])):
            duration,pose=cd[ptr+1+2*i:ptr+3+2*i]
            if duration!=255:
                assert 69<=pose<=85
                timing.extend([pose-69]*duration)
        assert len(timing)-start==length
    (out/'iceboss.bin').write_bytes(b''.join(lists)+timing+b''.join(tiles).ljust(492*32,b'\0'))


if __name__=='__main__':
    generate()
