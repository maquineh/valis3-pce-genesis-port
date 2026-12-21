"""Build the three STG3A rooms after running probe_phase3_floor.py."""
import json
import struct
import numpy as np
from pack_phase4 import CACHE, OUT, ROOT, actor_tiles, encode_tiles, sample
from cd_data import read_mode1_user_sectors
from pce2md import pce_color_to_md


def supports(room,bat):
    if room==2:
        return [224]*32
    values=json.loads((CACHE/f'464-{room}/floor.json').read_text())
    assert len(values)==bat.shape[1]
    return values


def platforms(block,room):
    """$53F1 updates eight oscillators. $5450 draws frame $28."""
    from render_pce_state import decode_sprite,word
    from pack_stage_state import pack_sprite
    cd=bytes(0xa000)+block[:0x6000]
    vram=bytes(8192)+block[0x6000:]
    ptr=word(cd,0xa7e4+2*0x28)
    canvas=np.zeros((16,48),dtype='u1')
    for n in reversed(range(cd[ptr])):
        flags,y,x,pattern=struct.unpack_from('<BbbH',cd,ptr+1+n*5)
        for j,row in enumerate(decode_sprite(vram,pattern,flags<<8,high_byte_first=True)):
            for i,index in enumerate(row):
                if index:
                    canvas[y+j,x+i+24]=index
    data=pack_sprite(canvas.tolist())
    assert len(data)==12*32
    for i in range(8):
        y=block[0x3c+i]*16-32-256*room
        if not 0<=y<224:
            continue
        assert block[0x74+i]&128
        assert all(block[base+i]==0 for base in (0x4c,0x54,0x7c,0x84,0x8c,0x94))
        data+=struct.pack('>HHBBH',block[0x44+i]*16,y,block[0x64+i],
                          block[0x5c+i],block[0x6c+i])
    assert len(data)==384+8*(4 if room==1 else 2)
    return data


def gate_art(block):
    from render_pce_state import decode_sprite,word
    from pack_stage_state import pack_sprite
    cd=bytes(0xa000)+block[:0x6000]
    vram=(bytes(8192)+block[0x6000:])[0x4000:]+bytes(0x4000)
    # $56B4 instantiates the two permanent room objects from these tables.
    assert cd[0xa9dc:0xa9de]==bytes([8,9])
    assert cd[0xa980:0xa982]==bytes([12,12])
    assert cd[0xa924:0xa926]==bytes([37,44])
    data=bytearray()
    for frame in range(0x47,0x50):
        ptr=word(cd,0xa7e4+2*frame)
        size=64 if frame==0x4f else 32
        origin=24 if size==64 else 8 if frame in (71,75) else 16 if frame<75 else 0
        canvas=np.zeros((size,size),dtype='u1')
        for n in reversed(range(cd[ptr])):
            flags,y,x,pattern=struct.unpack_from('<BbbH',cd,ptr+1+n*5)
            for j,row in enumerate(decode_sprite(vram,pattern,flags<<8,high_byte_first=True)):
                for i,index in enumerate(row):
                    if index:
                        assert 0<=y+j+size<size and 0<=x+i+origin<size
                        canvas[y+j+size,x+i+origin]=index
        data+=pack_sprite(canvas.tolist())
    ptr=word(cd,0xa798)
    for i in reversed(range(cd[ptr])):
        duration,pose=cd[ptr+1+2*i:ptr+3+2*i]
        data+=bytes([pose-0x47])*duration
    assert len(data)==192*32+67
    return data+bytes(1)


def castle_spawns(block,room):
    # $56E8 converts the coordinate bytes to feet and looks up the template.
    entries=[]
    for i in range(12,59):
        row=block[0x924+i]
        kind=block[0x9dc+i]&15
        if row//16!=room or not kind:
            continue
        assert 1<=kind<=4
        x=block[0x980+i]*16+8
        y=(row%16)*16-16
        entries.append((x,y,kind))
    entries.sort()
    assert len(entries)==(18,28)[room]
    return struct.pack('>H',len(entries))+b''.join(struct.pack('>HBB',*e) for e in entries)


def build():
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),464,40)
    sky=sample(464,0,block)[10:14,48:56].copy()
    actors=(OUT/'stage3a_state_actors.bin').read_bytes()
    heart=bytes((15 if v&15 else 0)|(240 if v&240 else 0) for v in actors[-32:])
    enemy_art=actor_tiles(464,block)
    sprites=actors[:192*32]+enemy_art[:346*32]+heart
    water=enemy_art[346*32:]
    assert len(water)==300*32
    assert len(sprites)==539*32
    (OUT/'castle_actors.bin').write_bytes(sprites)
    for r in range(3):
        bat=sample(464,r,block)
        floor=supports(r,bat)
        # Include one full mountain repeat even when obscured by the castle.
        stripe=bat[:,:8].copy()
        stripe[10:14]=sky
        tiles,lines,codes=encode_tiles(block,np.hstack([bat,stripe]),{1,3})
        assert len(tiles)<=384
        palette=b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)
        palette+=struct.pack('>16H',*(pce_color_to_md(int(v)) for v in
                              np.frombuffer(block[1124:1156],'<u2')))
        palette+=(OUT/'stage3a_state_actor_pal.bin').read_bytes()[96:128]
        data=struct.pack('>HHHH',len(floor)*8,464,r,63)+palette
        data+=b''.join(tiles).ljust(384*32,bytes(1))
        front=[]
        rear=[]
        for x in range(len(floor)):
            for y in range(4,32):
                w=int(bat[y,x])
                far=r!=2 and 10<=y<14 and w in sky[y-10]
                front.append(0 if far else codes[w])
                if x<len(floor)//2+16:
                    rear.append(codes[int(sky[y-10,x%8])] if r!=2 and 10<=y<14 else 0)
        data+=struct.pack(f'>{len(front)+len(rear)}H',*front,*rear)
        data+=bytes(h-32 if h else 0 for h in floor)
        data+=platforms(block,r)
        if r==2:
            data+=gate_art(block)
        else:
            data+=water+castle_spawns(block,r)
        (OUT/f'castle{r}.bin').write_bytes(data)
        print(r,len(data),len(tiles))


if __name__=='__main__':
    build()
