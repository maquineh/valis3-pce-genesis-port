"""Recover the first STG5A shaft by sampling the resident PCE room loader."""
from pathlib import Path
import struct
import subprocess
import sys
import numpy as np
from cd_data import read_mode1_user_sectors
from pce_gfx import bg_tile_pixels
from pce2md import pce_color_to_md

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/res/gfx"


def sample(room=0):
    parts = []
    for i in range(10):
        dest = ROOT / "build/stg5a-tower" / str(room) / str(i)
        subprocess.run([sys.executable, str(ROOT/"tools/probe_stg1a_rooms.py"),
                        "--state", str(ROOT/"states/stg3a_additional.mc4"),
                        "--sector", "664", "--room", str(room), "--spawn", str(2+16*room), str(i*16+6),
                        "--out-dir", str(dest)], check=True)
        raw = (dest/f"room{room}.vram.bin").read_bytes()
        bat = np.frombuffer(raw, "<u2")[:4096].reshape(64,64)
        # The VDC wraps its name table every 512 vertical pixels.
        start = i%2*32
        parts.append(bat[start:start+32,:32])
    return np.vstack(parts)


def crawler_map(room):
    """Read the collision bank selected by $417E and classify as $5F64."""
    from probe_phase2 import capture
    from probe_castle_actors import call
    e=capture((664,room,room,4 if not room else 5))
    call(e,0x417e)
    rows=[]
    for y in range(160):
        screen=e.read(0xa000+(y&240)+room)
        mask=0
        for x in range(16):
            cell=e.read(0xa900+256*screen+16*(y&15)+x)
            kind=e.read(0xa100+cell)
            if screen and kind<19 and e.read(0x5f9b+kind)&0xc0:
                mask|=1<<x
        rows.append(mask)
    return struct.pack('>160H',*rows)


def crawler_tiles(block):
    from render_pce_state import decode_sprite
    from pack_stage_state import pack_sprite
    vram=bytes(8192)+block[0x6000:]
    data=bytearray()
    for f in (57,58,54,55,51,52,48,49):
        p=struct.unpack_from('<H',block,0x7e4+f*2)[0]-0xa000
        flags,y,x,pattern=struct.unpack_from('<BbbH',block,p+1)
        assert (block[p],y,x)==(1,-16,-8)
        data+=pack_sprite(decode_sprite(vram,pattern,flags<<8,high_byte_first=True))
    assert len(data)==32*32
    return data


def ceiling_bars(block,gallery=False):
    from render_pce_state import decode_sprite
    from pack_stage_state import pack_sprite
    ids=[i for i in range(12,43) if block[0x9dc+i]==8 and (block[0x980+i]>=64)==gallery]
    assert ids==([38,39,40,41] if gallery else [12,22,23,24,26,27,31,33])
    template=block[156+8*19:156+9*19]
    assert template[4:8]==bytes([240,0,8,24]) and template[18]==10
    data=bytearray()
    for i in ids:
        x=block[0x980+i]*16+8-(1024 if gallery else 0)
        data+=struct.pack('>HH',x,block[0x924+i]*16)
    vram=bytes(8192)+block[0x6000:]
    p=struct.unpack_from('<H',block,0x7e4+99*2)[0]-0xa000
    pixels=np.zeros((16,48),dtype='u1')
    for j in range(block[p]):
        flags,y,x,pattern=struct.unpack_from('<BbbH',block,p+1+5*j)
        assert y==-24
        part=decode_sprite(vram,pattern,flags<<8,high_byte_first=True)
        pixels[:,x+24:x+24+len(part[0])]=part
    assert not pixels[:8].any() and pixels[8:].any()
    return data+pack_sprite(pixels[8:].tolist())


def build(bat,room=0):
    track = (ROOT/"build/extracted/data/track_02.bin").read_bytes()
    block = read_mode1_user_sectors(track,664,40)
    assert block[:5] == b"STG5A" and bat.shape == (320,32)
    palette = [pce_color_to_md(int(i)) for i in np.frombuffer(block[612:1124],"<u2")]
    colors = palette[:16] + palette[32:48]
    tiles = [bytes(32)]
    def tile(word):
        bank = word >> 12
        assert bank in (0,2,4)
        offset = 0x6000 + ((word & 4095)-256)*32
        pix = bg_tile_pixels(block[offset:offset+32])
        if bank == 4:
            pix = [[colors.index(palette[64+i]) if palette[64+i] in colors[:16] else i
                    for i in row] for row in pix]
        data = bytes(row[x]*16+row[x+1] for row in pix for x in range(0,8,2))
        if data not in tiles:
            tiles.append(data)
        return tiles.index(data) | (8192 if bank==2 else 0)
    front, back, floors, spikes = [], [], [], []
    for y,row in enumerate(bat):
        for x,w in enumerate(row):
            # Rear masonry repeats vertically. Retain the arch and traps on A.
            rear = int(bat[300+(y&1),x])
            if y<64:
                back.append(tile(rear))
            front.append(0 if w==rear else tile(int(w)))
        if y%2:
            continue
        mask = trap = 0
        for x,value in enumerate(row[::2]):
            if value in (0x210e,0x410e,0x212d,0x212e,0x212f,0x2141,0x2143,0x2145,
                         0x014b,0x214b,0x0166,0x016a,0x016c,0x162,0x172,0x174,0x178,0x17c,0x215d):
                mask |= 1 << x
            if value==0x147:
                trap |= 1 << x
        floors.append(mask)
        spikes.append(trap)
    assert len(tiles)<=176 and floors[157]&4
    if room==0:
        assert spikes[50]==0xfff0
    actors = (OUT/"stage2a2_state_pal.bin").read_bytes()[64:]
    data = bytes([0,63])+struct.pack(">32H",*colors)+actors
    data += b"".join(tiles).ljust(176*32,bytes(1))
    data += struct.pack(">12608H",*back,*front,*floors,*spikes)
    assert len(data)==30978
    guards=[]
    for i in (range(12,34) if room==0 else range(43,55)):
        if block[0x9dc+i]&15!=3 or block[0x980+i]//16!=room:
            continue
        x=block[0x980+i]%16
        row=block[0x924+i]+1
        assert floors[row]&(1<<x)
        guards.append((x*16+8,row*16))
    assert len(guards)==(3 if room else 2)
    data+=struct.pack('>H',len(guards))
    for x,y in guards:
        data+=struct.pack('>HH',x,y)
    if not room:
        from pack_phase4 import actor_tiles
        sprites=actor_tiles(664,block)[72*32:]
        assert len(sprites)==292*32
        data+=sprites
    data+=crawler_map(room)
    ids=[i for i in range(12,55) if block[0x9dc+i]&15==4 and block[0x980+i]//16==room]
    assert ids==([49,50] if room else [19,20,21])
    data+=struct.pack('>H',len(ids))
    for i in ids:
        data+=struct.pack('>HH',16*(block[0x980+i]%16)+8,16*(block[0x924+i]+1))
    if not room:
        data+=crawler_tiles(block)
    ids=[i for i in range(12,55) if block[0x9dc+i]&15==5 and block[0x980+i]//16==room]
    assert ids==([43,45,46,51,52] if room else [16,17,18])
    data+=struct.pack('>H',len(ids))
    for i in ids:
        x=block[0x980+i]%16
        y=block[0x924+i]+1
        assert floors[y]&(1<<x)
        data+=struct.pack('>HH',16*x+8,16*y)
    if not room:
        shots=actor_tiles(664,block,shooters=True)
        assert len(shots)==168*32
        data+=shots
        data+=ceiling_bars(block)
    ids=[i for i in range(12,55) if block[0x9dc+i]&15==6 and block[0x980+i]//16==room]
    assert ids==([47,48] if room else [13,14,28,29,32])
    data+=struct.pack('>H',len(ids))
    for i in ids:
        data+=struct.pack('>HH',16*(block[0x980+i]%16)+8,16*(block[0x924+i]+1))
    if not room:
        wings=actor_tiles(664,block,flyers=True)
        assert len(wings)==50*32
        data+=wings
    (OUT/("tower2.bin" if room else "tower.bin")).write_bytes(data)
    print(len(tiles),"tiles",sum(bool(f) for f in floors),"floor rows")


if __name__=="__main__":
    for room in (0,2):
        build(sample(room),room)
