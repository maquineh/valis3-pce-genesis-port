"""Pack STG2B forest and lake after probe_phase2.py and probe_phase2_floor.py."""
import json
import struct
import numpy as np
from pack_stage_state import pack_sprite
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,actor_tiles,encode_tiles,pce_color_to_md


def cham():
    raw=(OUT/'party.bin').read_bytes()
    result=bytearray()
    for pose in [0,1,4,7,8,14]:
        canvas=np.zeros((48,80 if pose==14 else 48),dtype='u1')
        for i in reversed(range(raw[80*pose])):
            ptr,x,y,w,h,line,_=struct.unpack_from('>HbbBBBB',raw,80*pose+8+8*i)
            assert line==3
            x+=16 if pose==14 else 24
            y+=56
            for tx in range(0,w,8):
                for ty in range(0,h,8):
                    src=np.frombuffer(raw,dtype='u1',count=32,offset=ptr).reshape(8,4)
                    tile=np.stack([src>>4,src&15],axis=2).reshape(8,8)
                    view=canvas[y+ty:y+ty+8,x+tx:x+tx+8]
                    view[tile!=0]=tile[tile!=0]
                    ptr+=32
        result.extend(pack_sprite(canvas[:,:48].tolist()))
        if pose==14:
            result.extend(pack_sprite(canvas[:,48:].tolist()))
    assert len(result)==240*32
    return bytes(result)


def build():
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),384,40)
    cache=ROOT/'build/phase2'
    colors=(OUT/'stage2b_state_pal.bin').read_bytes()
    for room,name in enumerate(('forest','lake')):
        a=np.load(cache/f'384-{room}.npy')
        cols=a.shape[1]
        front=a[4:].copy()
        if room:
            heights=[160]*cols
            # Move the distant tower into the last half-rate viewport.
            rear=front[:,:cols//2+16].copy()
            rear[:16,-32:]=front[:16,-32:]
            front[:16]=0
            # A separate water ramp retains both the night sky and highlights.
            a=a.copy()
            a[20:]=a[20:] | 0x4000
            data=bytearray(block)
            data[612+6*32:612+7*32]=block[612+2*32:612+3*32]
            front[16:]=a[20:]
            rear[16:]=a[20:,:cols//2+16]
            tiles,lines,codes=encode_tiles(data,a,{6,7})
        else:
            h=json.loads((cache/'384-0-0.json').read_text())
            heights=[v-32 if v else 0 for v in h]
            # Clip each foreground column just above its grass lip.
            # The first stretch supplies an uninterrupted forest skyline.
            rear=np.tile(front[:,:24],(1,10))[:,:cols//2+16]
            for i,v in enumerate(heights):
                if v:
                    front[:max(0,v//8-1),i]=0
                else:
                    front[:21,i]=0
            tiles,lines,codes=encode_tiles(block,a,{1})
        assert len(tiles)<=256
        pal=b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)
        if room:
            pal+=struct.pack('>16H',*(pce_color_to_md(int(v)) for v in np.frombuffer(block[1124:1156],'<u2')))
        else:
            pal+=colors[64:96]
        pal+=colors[96:128]
        data=struct.pack('>HHHH',cols*8,384,room,63)+pal+b''.join(tiles).ljust(256*32,bytes(1))
        for plane in (front,rear):
            data+=np.array([codes[int(w)] if w else 0 for w in plane.T.flat],dtype='>u2').tobytes()
        data+=bytes(heights)
        (OUT/f'{name}.bin').write_bytes(data)
        print(name,len(data),len(tiles))
    forest=actor_tiles(384,block,forest=True)
    assert len(forest)==176*32
    for i in range(12,34):
        x=block[0x980+i]*16
        y=block[0x924+i]*16-32
        kind=block[0x9dc+i]&15
        assert kind in (3,4,5,6) and y<224
        forest+=struct.pack('>HBBBB',x,y,kind,block[156+19*kind+16],0)
    (OUT/'forest_actors.bin').write_bytes(forest)
    sprites=actor_tiles(384,block)
    assert len(sprites)==452*32
    ids=[i for i in range(12,56) if block[0x924+i]//16==2 and block[0x9dc+i]&15]
    assert len(ids)==7 and all(block[0x9dc+i]==7 and block[0x924+i]==45 for i in ids)
    sprites+=bytes(block[0x980+i] for i in ids)+bytes([block[156+19*7+16]])
    (OUT/'lake_actors.bin').write_bytes(sprites)
    (OUT/'lake_cham.bin').write_bytes((OUT/'stage1a_roof_pal.bin').read_bytes()[98:130]+cham())


if __name__=='__main__':
    build()
