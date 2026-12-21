"""Pack the opening two screens from each late-stage PCE name table."""
from collections import Counter
from pathlib import Path
from struct import pack
import subprocess
import sys
import numpy as np
from cd_data import read_mode1_user_sectors
from pce_gfx import bg_tile_pixels
from pce2md import pce_color_to_md

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/res/gfx"
# sector, source room, first spawn x/y, vertical crop, source banks per MD line
ROOMS = [(504,0,8,125,36,((0,3),(1,))), (584,0,3,9,4,((0,),(1,4))),
         (624,0,2,12,4,((0,),(1,2))), (664,1,67,8,0,((0,),(2,)))]


def sample(sector,room,x,y,crop,banks):
    screens=[]
    for half in range(2):
        out=ROOT/"build/late-bat"/str(sector)/str(half)
        subprocess.run([sys.executable,str(ROOT/"tools/probe_stg1a_rooms.py"),
                        "--state",str(ROOT/"states/stg3a_additional.mc4"),
                        "--sector",str(sector),"--room",str(room),"--spawn",
                        str(x if not half else (x//16)*16+24),str(y),"--out-dir",str(out)],
                       check=True)
        raw=(out/f"room{room}.vram.bin").read_bytes()
        bat=np.frombuffer(raw,"<u2")[:4096].reshape(64,64)
        screens.append(bat[crop:crop+28,half*32:half*32+32])
    return np.hstack(screens)


def distance(a,b):
    return sum((((a>>n)&7)-((b>>n)&7))**2 for n in (1,5,9))


def build(track,bat,sector,room,x,y,crop,banks):
    block=read_mode1_user_sectors(track,sector,40)
    name=block[3:5].decode().lower()
    assert block[:3]==b"STG" and bat.shape==(28,64)
    palette=[pce_color_to_md(int(v)) for v in np.frombuffer(block[612:1124],"<u2")]
    colors=[Counter(),Counter()]
    images={}
    for word,count in Counter(map(int,bat.flat)).items():
        start=0x6000+((word&4095)-256)*32
        assert 0x6000<=start<len(block)
        bank=word>>12
        line=0 if bank in banks[0] else 1
        assert bank in banks[line]
        pixels=[palette[bank*16+i] if i else None
                for row in bg_tile_pixels(block[start:start+32]) for i in row]
        images[word]=(line,pixels)
        for c in pixels:
            if c is not None:
                colors[line][c]+=count
    lines=[[palette[0]]+[c for c,_ in cts.most_common(15)] for cts in colors]
    tiles=[bytes(32)]
    codes={}
    for word,(line,pixels) in images.items():
        pal=lines[line]
        indices=[0 if c is None else min(range(1,len(pal)),key=lambda j:distance(c,pal[j]))
                 for c in pixels]
        buf=bytes(a*16+b for a,b in zip(indices[::2],indices[1::2]))
        if buf not in tiles:
            tiles.append(buf)
        codes[word]=(line<<13)|tiles.index(buf)
    assert len(tiles)<=352
    front,back=[0]*2048,[0]*2048
    for j,row in enumerate(bat):
        for k,w in enumerate(row):
            pos=j*64+k
            rear=False
            if sector==504 and j<12:
                back[pos]=codes[row[48+k%16]]
                rear=w>>12==1 and k>=34
            elif sector==584:
                rear=j<12
            elif sector==624:
                if 6<=j<20:
                    back[pos]=codes[row[16+k%4]]
                    rear=w>>12!=0 or w==0x101
                elif j>=20 and 40<=k<46:
                    # Keep the pit empty regardless of the rear wall scroll.
                    continue
            elif sector==664:
                back[pos]=codes[row[24+k%8]]
                rear=w>>12==0
            if not rear:
                front[pos]=codes[w]
            elif sector in (584,624):
                back[pos]=codes[w]
    actors=(OUT/"stage3a_state_actor_pal.bin").read_bytes()[64:]
    if name.startswith("4"):
        actors=(OUT/"stage4a_hw2_pal.bin").read_bytes()[64:96]+actors[32:]
    if name=="5a":
        actors=bytes(b for lo,hi in zip(actors[1:32:2],actors[:32:2])
                     for b in (lo>>4,((lo&15)<<4)|hi))+actors[32:]
    data=b"".join(tiles).ljust(352*32,bytes(1))+bytes([0,63])
    data+=b"".join(pack(">16H",*(line+[0]*(16-len(line)))) for line in lines)+actors
    data+=pack(">4096H",*front,*back)
    assert len(data)==19586
    (OUT/f"late{name}.bin").write_bytes(data)
    print(name,len(tiles),"tiles")


if __name__=="__main__":
    track=(ROOT/"build/extracted/data/track_02.bin").read_bytes()
    for spec in ROOMS:
        build(track,sample(*spec),*spec)
