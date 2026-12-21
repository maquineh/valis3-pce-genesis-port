"""Pack the three STG2C rooms preceding the rooftop fight."""
from pathlib import Path
import struct
import numpy as np
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,actor_tiles,encode_tiles,pce_color_to_md


def supports(a):
    # Floor trim and exposed block tops on a 16x16 metatile grid.
    h=np.zeros((320,64),dtype='u1')
    for y in range(0,320,2):
        for x in range(4,60,2):
            w=a[y,x]
            if w==0x22de or (0x2180<=w<=0x2183 and
                             not 0x2180<=a[y-2,x]<=0x2183):
                h[y,x:x+2]=1
    # One-way inclined spans read from the staircase edges in the PCE BAT.
    for start,end,top,sign in [
            (96,160,224,-1),(160,224,192,1),(224,288,224,-1),
            (288,352,192,1),(352,416,224,-1),(288,416,576,-1),
            (384,416,880,-1),(288,352,928,-1),(192,256,976,-1),
            (96,160,1024,-1),(96,352,1088,1),(352,416,1664,1),
            (128,256,1920,1),(256,384,1984,-1),
            (128,256,2304,-1),(256,384,2240,1)]:
        for x in range(start,end,8):
            level=top+sign*((x-start+4)//2)
            h[level//8,x//8]=1+level%8
    return h


def valna():
    from pack_stage_state import pack_sprite
    raw=(OUT/'party.bin').read_bytes()
    colors=np.frombuffer((OUT/'stage1a_roof_pal.bin').read_bytes()[2:130],'>u2')
    # Merge secondary costume accents into line 3.
    def distance(a,b):
        return sum((int(a>>k&7)-int(b>>k&7))**2 for k in (1,5,9))
    lut=[0 if not i%16 else min(range(1,16),key=lambda j:distance(v,colors[48+j]))
         for i,v in enumerate(colors)]
    data=bytearray(colors[48:].tobytes())
    for pose in [32,33,36,44,39,40,52]:
        canvas=np.zeros((48,64) if pose!=52 else (16,16),dtype='u1')
        for i in reversed(range(raw[80*pose])):
            ptr,x,y,w,h,line,_=struct.unpack_from('>HbbBBBB',raw,80*pose+8+8*i)
            x+=24 if pose!=52 else 8
            y+=56 if pose!=52 else 8
            for tx in range(0,w,8):
                for ty in range(0,h,8):
                    src=np.frombuffer(raw,dtype='u1',count=32,offset=ptr).reshape(8,4)
                    tile=np.stack([src>>4,src&15],axis=2).reshape(8,8)
                    view=canvas[y+ty:y+ty+8,x+tx:x+tx+8]
                    view[tile!=0]=np.array(lut)[line*16+tile[tile!=0]]
                    ptr+=32
        data.extend(pack_sprite(canvas.tolist()))
    assert len(data)==293*32
    (OUT/'keep_valna.bin').write_bytes(data)


def build():
    valna()
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),424,40)
    cache=ROOT/'build/phase2'
    for r in range(3):
        a=np.load(cache/f'424-{r}.npy')
        tilemap=a.copy()
        if not r:
            # The same PCE palette contains foreground stone and blue brick.
            # Split it so the warm staircase keeps a separate MD ramp.
            warm=(a>=0x2180)&(a<=0x219f) | ((a>=0x22ae)&(a<=0x22fd))
            tilemap[warm]+=0x4000
            copy=bytearray(block)
            copy[804:836]=block[676:708]
            tiles,lines,codes=encode_tiles(copy,np.vstack([tilemap[:4],tilemap]),{6,3})
        else:
            tiles,lines,codes=encode_tiles(block,np.vstack([a[:4],a]),{1})
        assert len(tiles)<=352
        palette=b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)
        palette+=struct.pack('>16H',*(pce_color_to_md(int(v)) for v in np.frombuffer(block[1156:1188],'<u2')))
        palette+=(OUT/'stage2b_state_pal.bin').read_bytes()[96:128]
        data=struct.pack('>HHHH',a.shape[1]*8,a.shape[0]*8,r,63)+palette
        data+=b''.join(tiles).ljust(352*32,bytes(1))
        front=np.array([codes[int(w)] for w in tilemap.flat],dtype='>u2').reshape(a.shape)
        if r==0:
            data+=front.tobytes()+supports(a).tobytes()
        else:
            rear=front.copy()
            if r==1:
                front[:22,:]=0
            else:
                front[:,12:]=0
            data+=front.tobytes()+rear.tobytes()
        (OUT/f'keep{r}.bin').write_bytes(data)
        print(r,len(data),len(tiles))
    hero=(OUT/'stage2b_state_actors.bin').read_bytes()
    poses=b''.join(hero[i*1536:i*1536+1536] for i in [0,1,2,3,7,8])
    sprites=actor_tiles(424,block)
    assert len(sprites)==580*32
    bolts=sprites[556*32:]
    sprites=sprites[:556*32]
    records=[]
    for i in range(12,60):
        if block[0x924+i]==255:
            continue
        x=16*block[0x980+i]
        y=16*block[0x924+i]
        kind=block[0x9dc+i]&15
        assert 3<=kind<=5
        records.append(struct.pack('>HHBB',x,y,kind,block[156+kind*19+16]))
    assert len(records)==28 and all(int.from_bytes(v[:2],'big')<512 for v in records[:26])
    sprites+=b''.join(records)
    for k in (0,3,4,5):
        src=156+19*k
        sprites+=block[src+4:src+12]+block[src+18:src+19]
    (OUT/'keep_actors.bin').write_bytes(poses+sprites+bolts)


if __name__=='__main__':
    build()
