"""Recover both STG5A galleries from the resident PCE initializer."""
from pathlib import Path
import subprocess
import sys
import struct
from collections import Counter

import numpy as np
from cd_data import read_mode1_user_sectors
from pce_gfx import bg_tile_pixels
from pce2md import pce_color_to_md
from pack_late_rooms import distance

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'game/res/gfx'


def sample(room):
    screens=[]
    for i in range(12 if room==1 else 6):
        dest=ROOT/'build/stg5a-gallery'/str(room)/str(i)
        subprocess.run([sys.executable,str(ROOT/'tools/probe_stg1a_rooms.py'),
                        '--state',str(ROOT/'states/stg3a_additional.mc4'),
                        '--sector','664','--room',str(room),'--spawn',
                        str(72+i*16),str(8 if room==1 else 44),'--out-dir',str(dest)],check=True)
        raw=(dest/f'room{room}.vram.bin').read_bytes()
        table=np.frombuffer(raw,'<u2')[:4096].reshape(64,64)
        start=i%2*32
        screens.append(table[:32,start:start+32])
    return np.hstack(screens)


def floor(column):
    for y in reversed(range(7,14)):
        code=column[y]
        if code in (0x210e,0x2141,0x2143,0x2145):
            return y*16,0
        if code==0x214b:
            return y*16,1
        if code==0x215b:
            return y*16-8,1
        if code==0x215d:
            return y*16,-1
        if code in (0x1a2,0x1a6,0x1aa):
            return y*16+8,-1
    return 0,0


def ceiling_drops(block,height):
    """STG5A $9ACE. The final entry of each one-shot animation
    switches state on entry. Retain the subpixel overshoot before impact."""
    from pack_phase4 import actor_tiles
    def frames(anim):
        p=struct.unpack_from('<H',block,0x744+2*anim)[0]-0xa000
        return [block[p+2+i*2] for i in reversed(range(block[p]))
                for _ in range(block[p+1+i*2])]
    form=frames(47)[:-4]
    fall=frames(48)
    splash=frames(49)[:-64]
    assert len(form)==106 and len(splash)==76
    data=bytearray()
    for i in (56,58,59):
        assert block[0x9dc+i]==9 and block[0x924+i]==0x24
        x=(block[0x980+i]-64)*16+8
        data.extend(struct.pack('>HH',x,height[x]))
    tiles=actor_tiles(664,block,drops=True)
    assert len(tiles)==32*32
    data.extend(tiles)
    for floor in (112,176):
        seq=[(96,f) for f in form]
        y=96
        n=0
        while y<floor*2:
            seq.append((y,fall[n%len(fall)]))
            n+=1
            y+=min(n,5)
        seq.append((y,fall[n%len(fall)]))
        seq.extend((floor*2,f) for f in splash)
        assert len(seq)==(211 if floor==112 else 237)
        for y,f in seq:
            data.extend(struct.pack('>H',(y<<7)|(127 if f==255 else f)))
    return data


def build(room,bat):
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),664,40)
    assert block[:5]==b'STG5A'
    crop=0 if room==1 else 32
    height=[]
    for col in bat[::2,::2].T:
        y,slope=floor(col)
        height.extend((y-crop+slope*(i//2) if y else 0) for i in range(16))
    assert height[32]==(128 if room==1 else 160)
    pal=[pce_color_to_md(int(v)) for v in np.frombuffer(block[612:1124],'<u2')]
    colors=[Counter(),Counter()]
    images={}
    for w,n in Counter(map(int,bat.flat)).items():
        bank=w>>12
        line=int(bank in (1,2,4))
        pos=0x6000+((w&4095)-256)*32
        pixels=[pal[bank*16+i] if i else None
                for row in bg_tile_pixels(block[pos:pos+32]) for i in row]
        images[w]=(line,pixels)
        for c in pixels:
            if c is not None:
                colors[line][c]+=n
    lines=[[0]+[c for c,_ in freq.most_common(15)] for freq in colors]
    tiles=[bytes(32)]
    codes={}
    for w,(line,pixels) in images.items():
        lut=lines[line]
        idx=[0 if c is None else min(range(1,len(lut)),key=lambda j:distance(c,lut[j]))
             for c in pixels]
        data=bytes(a*16+b for a,b in zip(idx[::2],idx[1::2]))
        if data not in tiles:
            tiles.append(data)
        codes[w]=tiles.index(data)|(line<<13)
    assert len(tiles)<=352
    # Scroll the inner brickwork at half speed, keeping arches and slopes on A.
    rear=[]
    front=[]
    for y in range(28):
        row=bat[y+crop//8]
        # Each 16px course uses two banks of 8px tiles. The first
        # screen can hide the upper courses behind the ceiling.
        dy=y+crop//8-(6 if room==1 else 8)
        base=0x180+(dy&~1)+16*(dy&1)
        wall=0<=dy<16 and base in row and base+1 in row
        for x in range(64):
            rear.append(codes[base+x%2] if wall else 0)
        for x,w in enumerate(map(int,row)):
            scroll=wall and w==base+x%2 and (room==1 or x<144)
            front.append(0 if scroll else codes[w])
    front=np.array(front).reshape(28,-1).T.flatten().tolist()
    actors=(OUT/'stage2a2_state_pal.bin').read_bytes()[64:]
    data=bytes([0,63])+b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)+actors
    data+=b''.join(tiles).ljust(352*32,bytes(1))
    data+=struct.pack(f'>{len(rear)+len(front)}H',*rear,*front)+bytes(height)
    if room==1:
        from pack_phase4 import actor_tiles
        spikes=[i for i in range(34,43) if block[0x9dc+i]&15==7]
        assert spikes==[35,36,42]
        for i in spikes:
            x=16*(block[0x980+i]-64)+8
            assert block[0x924+i]==15 and not height[x]
            data+=struct.pack('>H',x)
        guards=[i for i in range(34,43) if block[0x9dc+i]&15==3]
        assert guards==[34,37]
        for i in guards:
            x=16*(block[0x980+i]-64)+8
            assert height[x]==16*(block[0x924+i]+1)
            data+=struct.pack('>H',x)
        data+=actor_tiles(664,block)
        from pack_tower import ceiling_bars
        data+=ceiling_bars(block,True)
    else:
        data+=ceiling_drops(block,height)
    (OUT/f'gallery{room}.bin').write_bytes(data)
    print(room,len(tiles),len(data),'gaps',[(i,j) for i,j in enumerate(height[::16]) if not j])


if __name__=='__main__':
    for room in (1,3):
        build(room,sample(room))
