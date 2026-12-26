"""Pack eight PCE rooms after running probe_phase4_floor.py."""
import itertools
import json
import struct
from collections import Counter
from pce2md import pce_color_to_md
from pce_gfx import bg_tile_pixels
from pack_late_rooms import distance
from pathlib import Path
import contextlib,io,sys
import numpy as np
from cd_data import read_mode1_user_sectors
import probe_stg1a_rooms

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/"build/phase4-bat"
OUT=ROOT/"game/res/gfx"


def sample(sector,room,block):
    desc=block[20+8*room:28+8*room]
    x,y,last,bottom,_,spawn,_,_=desc
    assert y==bottom and not (last-x)%16
    parts=[]
    for col in range(x,last+1,16):
        dest=CACHE/f"{sector}-{room}"/str(col)
        path=dest/f"room{room}.vram.bin"
        if not path.exists():
            old=sys.argv
            try:
                sys.argv=["probe","--max-steps","450000","--sector",str(sector),"--room",str(room),"--spawn",
                          str(col+8),str(spawn),"--state",str(ROOT/"states/stg3a_additional.mc4"),
                          "--out-dir",str(dest)]
                with contextlib.redirect_stdout(io.StringIO()):
                    probe_stg1a_rooms.main()
            finally:
                sys.argv=old
        bat=np.frombuffer(path.read_bytes(),"<u2")[:4096].reshape(64,64)
        a,b=(y*2)%64,(col*2)%64
        parts.append(bat[a:a+32,b:b+32])
    return np.hstack(parts)


def rooms():
    track=(ROOT/"build/extracted/data/track_02.bin").read_bytes()
    for sector in [544,584,624]:
        block=read_mode1_user_sectors(track,sector,40)
        for room in range(block[17]):
            yield sector,room,block,sample(sector,room,block)


def terrain(sector,room,bat):
    raw=json.loads((CACHE/f'{sector}-{room}/floor.json').read_text())
    assert len(raw)==bat.shape[1]
    values=np.array(raw,dtype=int)
    if sector==584:
        # Moving sand may never produce three stable Y samples. Keep its
        # adjacent slopes connected where the source probe did not settle.
        good=np.flatnonzero(values)
        values=np.rint(np.interp(np.arange(len(values)),good,values[good])).astype(int)
        values=np.minimum(values,224)
    elif sector==624:
        # High icicles can obscure support below. Prefer exposed ice on
        # the lower route where a source drop passed through a moving gap.
        for i in range(0,len(values),2):
            tops=np.flatnonzero(bat[::2,i]==0x110)
            if len(tops) and tops[-1]>=7:
                for x in (i,i+1):
                    if not values[x] or values[x]<112:
                        values[x]=int(tops[-1])*16
        # The initializer has no active moving objects. Insert individual
        # floating ice shelves in spans beyond a held jump.
        cursor=0
        for solid,g in itertools.groupby(values.copy(),bool):
            size=len(list(g))
            if not solid and size>=8:
                left=values[max(0,cursor-1)] or 176
                right=values[min(len(values)-1,cursor+size)] or 176
                count=(size+4)//10
                for n in range(1,count+1):
                    x=cursor+n*size//(count+1)-2
                    top=int(round((left+(right-left)*n/(count+1))/16))*2
                    values[x:x+4]=top*8
                    bat[top:top+2,x:x+4]=[[0x110,0x111]*2,[0x130,0x131]*2]
            cursor+=size
    return np.where(values,values-32,0)


def actor_tiles(sector,block,forest=False,*,drops=False,shooters=False,flyers=False,trial=False):
    """Decode feet-relative PCE descriptors into 32x32 or smaller SAT pieces."""
    from render_pce_state import decode_sprite,word
    cd=bytes(0xa000)+block[:0x6000]
    vram=bytes(8192)+block[0x6000:]
    result=bytearray()

    def pose(frame,width,height,origin_x,origin_y):
        ptr=word(cd,0xa7e4+2*frame)
        assert 0xa000<=ptr and 0<cd[ptr]<=16
        canvas=np.zeros((height,width),dtype='u1')
        for n in reversed(range(cd[ptr])):
            flags,y,x,pattern=struct.unpack_from('<BbbH',cd,ptr+1+n*5)
            # The guard bank follows the mirrors in STG3B. The
            # descriptor patterns are relative to the second bank.
            if sector==504 and trial and 66<=frame<=72:
                pattern+=0x100
            rows=decode_sprite(vram,pattern,flags<<8,high_byte_first=True)
            for j,row in enumerate(rows):
                for i,index in enumerate(row):
                    if index:
                        xx,yy=x+i+origin_x,y+j+origin_y
                        assert 0<=xx<width and 0<=yy<height,(frame,xx,yy)
                        canvas[yy,xx]=index
        if sector in (384,424,464,504,664):
            # draw_actor enumerates the two upper pieces first.
            from pack_stage_state import pack_sprite
            result.extend(pack_sprite(canvas.tolist()))
            return
        for x in range(0,width,32):
            for y in range(0,height,32):
                piece=canvas[y:y+32,x:x+32]
                for tx in range(0,piece.shape[1],8):
                    for ty in range(0,piece.shape[0],8):
                        tile=piece[ty:ty+8,tx:tx+8]
                        result.extend((tile[:,::2]*16+tile[:,1::2]).tobytes())

    if sector==664 and flyers:
        for f in (82,83):
            pose(f,40,40,20,36)
    elif sector==664 and shooters:
        for f in range(64,70):
            pose(f,32,48,16,48)
        for f in range(76,79):
            pose(f,16,32,8,24)
    elif sector==664 and drops:
        for f in (88,89,91,93,95,96,97,98):
            pose(f,16,16,8,16)
    elif sector==664:
        for f in (79,80,81):
            pose(f,32,48,16,48)
        for f,w,x in ((41,48,16),(42,48,16),(43,64,32),(44,64,32),
                      (45,80,16),(46,64,16)):
            pose(f,w,48,x,48)
        pose(47,32,32,14,32)
    elif sector==384 and forest:
        for f in (0x36,0x37,0x38):
            pose(f,32,32,16,32)
        for f in (0x3a,0x3b,0x3c,0x3d,0x3e):
            pose(f,32,48,16,48)
        for f in (0x3f,0x40):
            pose(f,16,16,8,16)
    elif sector==384:
        for f in range(0x32,0x35):
            pose(f,48,48,24,48)
        for f in (0x29,0x2a):
            pose(f,112,16,48,16)
        for f in range(0x4a,0x50):
            pose(f,48,64,16,64)
    elif sector==424:
        for f in (0x33,0x34,0x35):
            pose(f,48,48,24,48)
        pose(0x36,48,48,22,48)
        pose(0x37,48,64,23,64)
        for f in (42,43,44,46,47,48):
            pose(f,32,32,16,32)
        pose(56,32,48,16,48)
        for f in (49,50):
            pose(f,16,8,8,8)
        pose(57,32,48,16,48)
        pose(58,32,48,16,48)
        pose(59,48,48,24,48)
        pose(60,80,48,16,48)
        pose(0x41,32,64,16,64)
        pose(0x40,64,64,24,64)
        pose(62,32,32,20,16)
        pose(63,16,32,8,16)
    elif sector==464:
        for f in range(0x36,0x39):
            pose(f,32,48,16,48)
        pose(0x39,32,64,16,64)
        pose(0x3a,64,48,16,48)
        for f in range(0x3d,0x40):
            pose(f,32,64,10,64)
        pose(0x41,32,16,10,9)
        for f in range(0x44,0x47):
            pose(f,48,40,27,40)
        for f in range(0x2f,0x35):
            pose(f,48,56,16,56)
        for f in (0x2d,0x2e):
            pose(f,32,16,16,16)
        for f in range(0x40,0x44):
            pose(f,32,16,16,8)
    elif sector==504 and trial:
        for f in range(66,69):
            pose(f,32,48,16,48)
        pose(69,32,64,16,64)
        pose(70,64,56,16,48)
        for f in (71,72):
            pose(f,32,48,16,48)
    elif sector==504:
        for f in range(0x35,0x39):
            pose(f,32,48,16,48)
        pose(0x39,64,32,32,32)
        for f in range(0x3a,0x3d):
            pose(f,32,64,16,64)
        pose(0x2f,32,48,16,48)
        pose(0x30,48,48,24,48)
        for f in (0x32,0x33):
            pose(f,16,48,9,48)
        pose(0x34,32,48,17,48)
        # The trial reuses the bridge sentry and statue VRAM.
        for f in (0x29,0x2a):
            pose(f,48,48,24,48)
        pose(0x2b,32,48,16,48)
        for f in (0x2c,0x2d,0x2e):
            pose(f,16,48,8,48)
        pose(0x31,32,48,16,48)
    else:
        for f in (0x2f,0x30):
            pose(f,64,48,32,48)
        for f in (0x31,0x32):
            pose(f,16,16,8,16)
        for f in range(0x40,0x43):
            pose(f,32,32,16,32)
    return result


def encode_tiles(b,bat,grouping):
    tiles=[bytes(32)]
    pal=[pce_color_to_md(int(v)) for v in np.frombuffer(b[612:1124],'<u2')]
    # Keep the cemetery ground, sand and ice on their own line.
    images={}
    used=[Counter(),Counter()]
    for w,n in Counter(map(int,bat[4:].flat)).items():
        bank=w>>12
        line=int(bank in grouping)
        pos=0x6000+((w&4095)-256)*32
        assert 0x6000<=pos<len(b)
        pix=[pal[16*bank+k] if k else None
             for row in bg_tile_pixels(b[pos:pos+32]) for k in row]
        images[w]=(line,pix)
        for c in pix:
            if c is not None: used[line][c]+=n
    lines=[[pal[0]]+[c for c,_ in freq.most_common(15)] for freq in used]
    codes={}
    for w,(line,pix) in images.items():
        lut=lines[line]
        idx=[0 if c is None else min(range(1,len(lut)),key=lambda j:distance(c,lut[j]))
             for c in pix]
        t=bytes(a*16+b for a,b in zip(idx[::2],idx[1::2]))
        if t not in tiles: tiles.append(t)
        codes[w]=(line<<13)|tiles.index(t)
    return tiles,lines,codes


def cemetery(block,room,desert=False,ice=False):
    """Encode original descriptor pieces once, sharing the long lightning strips."""
    from render_pce_state import word,decode_sprite
    from pack_stage_state import pack_sprite
    cd=bytes(40960)+block
    vram=bytes(8192)+block[0x6000:]
    tiles=bytearray()
    index={}
    descriptors=bytearray()
    banks=[(0,192,762),(192,688,976)] if ice else [(0,192,448),(192,384,762),(384,688,976)]
    for frame in range(41,69) if ice else range(41,75) if desert else (41,42,43,44,47,48,49,*range(55,63)):
        p=word(cd,0xa7e4+2*frame)
        pieces=[]
        for i in range(cd[p]):
            flags,y,x,pat=struct.unpack_from('<BbbH',cd,p+1+i*5)
            pixels=decode_sprite(vram,pat,flags<<8,high_byte_first=True)
            for j in range(0,len(pixels),32):
                rows=pixels[j:j+32]
                raw=bytes(pack_sprite(rows))
                if raw not in index:
                    start=len(tiles)//32
                    if desert or ice:
                        for low,high,base in banks:
                            if start+len(raw)//32<=high:
                                start=max(start,low)
                                tiles.extend(bytes(start*32-len(tiles)))
                                index[raw]=base+start-low
                                break
                        else:
                            raise ValueError("sprite bank overflow")
                    else:
                        index[raw]=976+start
                    tiles.extend(raw)
                pieces.append(struct.pack('>HbbBB',index[raw],x,y+j,len(rows[0])//8,len(rows)//8))
        assert len(pieces)<=8
        descriptors+=b''.join(pieces).ljust(48,bytes(1))
    assert len(tiles)<=(688 if desert or ice else 304)*32,len(tiles)
    records=[]
    for i in range(12,38 if desert else 60):
        row=block[0x924+i]
        if row//16!=room*2:
            continue
        kind=block[0x9dc+i]&15
        src=156+19*kind
        assert kind in ((1,3,4,5,6) if desert else range(3,9))
        records.append(struct.pack('>HBBBB',16*block[0x980+i],16*(row%16)-16,
                                   kind,block[src+16],block[src+18]))
    assert len(records)==((19,6,11)[room] if ice else (11,9,5)[room] if desert else (27 if room else 21))
    return struct.pack('>HH',len(tiles)//2,len(records))+tiles+descriptors+b''.join(records)


def cave_walls():
    """Pack $5F64's two solid flags into one 16-bit mask per column."""
    from probe_castle_actors import call,write_work
    from probe_phase2 import capture
    e=capture((624,0,12,0))
    call(e,0x417e)
    masks=[]
    for x in range(256):
        mask=0
        for y in range(16):
            write_work(e,0x20d2,x)
            write_work(e,0x20d3,y)
            call(e,0x5f64)
            if e.read(0x20f8)&0xc0:
                mask|=1<<y
        masks.append(mask)
    return struct.pack('>256H',*masks)


def guard_sky(out):
    """Prepare the last screen's alternate sky in unused terrain slots.

    The camera locks at x=1280. Plane A covers the lower part of B, so
    line 1 can take the last three sky rows without changing a visible
    grain of sand. Keep the scrolling map and its palette for retries.
    """
    cells=np.frombuffer(out,'>u2',28*(192+112),136+640*32).reshape(-1,28)
    tiles=np.frombuffer(out,'u1',640*32,136).reshape(640,32)
    assert (cells&2047).max()<384 and not tiles[384:408].any()
    front,back=cells[160:192],cells[-32:]
    assert not front[:,:12].any() and np.all((front[:,12:]&0x6000)==0x2000)
    sand=tiles[front[:,12:]&2047]
    assert (sand&15).all() and (sand>>4).all()  # no holes over plane B
    assert not np.isin([sand&15,sand>>4],[8,9,10]).any()
    assert not (back[:,:12]&0x6000).any()
    sky=tiles[back[:,:9]&2047]
    assert not np.isin([sky&15,sky>>4],[6,8,9]).any()

    # Tiles 384..395 are line-1 copies of 26..37. 002 and 202 already
    # exist at 6 and 7. Move 404/402/204 into the three unused entries.
    band=back[:,9:12].T
    assert set((band&2047).flat)==set(range(26,38))
    lut=np.zeros(16,dtype='u1')
    lut[5:10]=[8,9,10,6,7]
    raw=tiles[26:38]
    assert np.all(lut[raw>>4]) and np.all(lut[raw&15])
    tiles[384:396]=lut[raw>>4]*16+lut[raw&15]
    # Row-major VDP words followed by two CRAM lines. See guard_sky()
    # in sandguard.h. All data fits below the first actor tile at 448.
    tiles[400:406]=np.frombuffer(((band+384-26)|0x2000).astype('>u2').tobytes(),'u1').reshape(6,32)
    palette=np.frombuffer(out,'>u2',32,8).copy().reshape(2,16)
    assert palette[1,6:8].tolist()==palette[0,8:10].tolist()==[0x002,0x202]
    palette[1,8:11]=palette[0,5:8]
    palette[0,[6,8,9]]=[0x666,0x888,0x020]
    tiles[406:408]=palette.view('u1')


def guard_projectiles(data):
    """STG4B end room. Shared MD $5D and $5E shapes, PCE timing and low shot."""
    width,sector,room=struct.unpack_from('>3H',data)
    assert (width,sector,room)==(1536,584,2)
    count=28*(width//8+width//16+16)
    cells=struct.unpack_from(f'>{count}H',data,136+640*32)
    for t in {a&2047 for a in cells if not (a&0x6000)}:
        assert t<640 and max(data[136+t*32:168+t*32].hex())<='9'
    out=bytearray(data)
    assert out[28:40]==bytes(12)
    struct.pack_into('>6H',out,28,0x240,0x260,0x480,0x4c0,0xaaa,0xeee)
    guard_sky(out)
    ink={0:0,1:9,2:10,3:11,4:12,5:13,8:14,11:6,12:8,13:14,15:15}
    # Room 28, $5E. Source inks 8 and 13 each span more than one MD
    # shade. Coordinates are (x,y) in the unflipped 32x32 poses 91..94.
    gray=(
        ((14,2),(13,4),(29,14),(1,16),(2,17),(3,17),(4,18),(13,27),(14,29)),
        ((11,2),(12,3),(13,4),(9,5),(25,9),(25,10),(29,10),(28,11),(26,12),
         (27,12),(5,19),(3,20),(2,21),(6,22),(18,27),(19,28),(20,29)),
        (),
        ((20,2),(19,3),(18,4),(22,5),(2,10),(6,10),(3,11),(4,12),(5,12),
         (26,19),(27,19),(28,20),(25,21),(29,21),(25,22),(13,27),(12,28),(11,29)))
    # Tile 448/452 (rising), 1400..1463 (ring). The bottom of
    # the low shot uses separate STG4B tiles 1464..1471 on line 2.
    start=len(out)-130*128
    for idx in [0,1,*range(112,128)]:
        offset=start+128*idx
        raw=np.frombuffer(data,'u1',128,offset)
        src=np.stack([raw>>4,raw&15],axis=1).reshape(2,2,8,8).transpose(1,2,0,3).reshape(16,16)
        assert set(np.unique(src))<=ink.keys()
        dst=np.array([ink.get(i,0) for i in range(16)],dtype='u1')[src]
        if idx<2:
            # Both 16x16 forms use the lighter inner edge in room 28.
            for y,x in ((3,6),(3,7),(3,8),(4,5),(5,4),(6,4),(7,4),(8,4)):
                assert src[y,x]==2
                dst[y,x]=11
        else:
            pose,part=divmod(idx-112,4)
            for x,y in gray[pose]:
                if (y//16)*2+x//16==part:
                    assert src[y%16,x%16]==(8 if (x,y)==(1,16) else 13)
                    dst[y%16,x%16]=8
            if idx==112:
                assert src[8,15]==src[13,8]==8
                dst[8,15]=dst[13,8]=15
        out[offset:offset+128]=(dst[:,::2]*16+dst[:,1::2]).reshape(2,8,2,4).transpose(2,0,1,3).tobytes()
    return bytes(out)


def guard_body(data):
    """Match USA $5C indices on the five registered STG4B poses only.

    GX room 28, mirrored within opaque bounds. PCE frames 75,76,77,79,80
    correspond to MD frames 680,707,714,959,967. Keep the PCE normal
    palette, placement and timing. Offsets are y*16+x in the first opaque
    SAT piece. Each (old ink, new ink) pair checks its source before use.
    """
    changes={
        976: {
            (3,2): [110, 125],
        },
        980: {
            (2,11): [149, 151],
            (3,4): [81, 82, 83, 84, 96, 115],
            (4,5): [97],
            (5,4): [102],
            (13,12): [150, 164, 168],
            (13,15): [201, 218, 234, 251],
        },
        984: {
            (3,2): [251],
            (9,10): [98],
            (10,9): [84, 99, 100, 114, 115, 116, 117, 130, 146],
            (11,10): [106],
            (11,12): [21, 37, 54],
            (12,13): [38, 150],
            (13,11): [75],
            (13,12): [104],
            (13,15): [23, 40, 72],
            (14,9): [177, 192],
            (15,13): [73],
        },
        988: {
            (11,10): [42],
        },
        992: {
            (2,3): [10, 25, 42, 59],
            (13,15): [5, 21],
        },
        996: {
            (2,3): [80, 97],
            (3,4): [96, 113],
        },
        1004: {
            (13,15): [179, 180, 181, 184, 193, 194],
        },
        1008: {
            (2,3): [44, 45, 46, 47],
            (3,4): [108, 109, 110, 124],
            (4,5): [61, 62, 92, 93],
            (10,9): [235, 253],
            (11,12): [175],
            (13,12): [142],
        },
        1012: {
            (11,12): [176],
            (12,13): [177],
            (13,12): [147, 164, 197, 230],
            (13,15): [162, 179, 195, 196, 212],
        },
        1020: {
            (3,4): [26],
            (4,5): [28, 29],
            (5,4): [31],
            (10,9): [53],
            (11,10): [134],
            (11,12): [201],
            (12,13): [5],
            (14,10): [204, 223],
            (15,13): [38],
        },
        1028: {
            (2,3): [21, 37, 53, 69, 85],
            (3,4): [7, 23, 39, 55, 71],
            (4,5): [24, 40, 56],
            (13,12): [120, 137, 154, 186, 202, 217],
        },
        1032: {
            (11,10): [201],
            (12,11): [238, 252],
            (13,12): [236, 251],
        },
        1036: {
            (3,4): [20],
            (11,10): [214, 232, 249],
            (13,12): [171],
        },
        1060: {
            (10,9): [101],
        },
        1080: {
            (2,0): [24, 41, 57, 74, 107],
            (2,3): [2, 17, 34, 51, 72, 88, 105],
            (3,2): [122, 123],
            (3,4): [104],
        },
        1084: {
            (2,3): [29, 45, 61, 77, 93],
            (3,4): [15, 31, 47, 63, 79],
        },
    }
    out=bytearray(data)
    # The alternate bank ends with 496 tiles starting at 976. Find all
    # users before splitting pieces shared with unregistered poses.
    art=len(out)-496*32
    lists=art-24*32-22*114
    uses={t:[] for t in changes}
    for frame in range(75,85):
        start=lists+(frame-75)*114
        for i in range(out[start+1]):
            pos=start+4+i*4
            tile=struct.unpack_from('>H',out,pos)[0]
            if tile in uses:
                uses[tile].append((frame,pos))

    # The room DMA loads these gaps between terrain, the locked sky
    # (384..407), hot bases (408..415) and desert actors (448 onward).
    cells=np.frombuffer(out,'>u2',304*28,136+640*32)
    assert (cells&2047).max()<368
    spare=[*range(368,384,4),*range(416,448,4)]
    registered={75,76,77,79,80}
    for tile,groups in changes.items():
        start=art+32*(tile-976)
        raw=np.frombuffer(data,'u1',128,start)
        pix=np.stack([raw>>4,raw&15],axis=1).reshape(2,2,8,8).transpose(1,2,0,3).reshape(16,16)
        for (old,new),points in groups.items():
            assert np.all(pix.flat[points]==old)
            pix.flat[points]=new
        entries=uses[tile]
        assert any(f in registered for f,_ in entries)
        if any(f not in registered for f,_ in entries):
            variant=spare.pop(0)
            start=136+32*variant
            assert not any(out[start:start+128])
            for frame,pos in entries:
                if frame in registered:
                    struct.pack_into('>H',out,pos,variant)
        out[start:start+128]=(pix[:,::2]*16+pix[:,1::2]).reshape(2,8,2,4).transpose(2,0,1,3).tobytes()
    assert not spare
    return bytes(out)


def guard_palettes(data):
    """STAGE4B3 only. Keep the PCE desert line outside the five MD poses."""
    out=bytearray(data)
    room=np.frombuffer(out,'>u2',64,8).reshape(4,16)
    terrain=np.frombuffer(out,'u1',640*32,136).reshape(640,32)
    locked=terrain[406:408].view('>u2')
    extra=terrain[396:400].view('>u2')
    art=np.frombuffer(out,'u1',520*32,len(out)-520*32).reshape(520,32)
    assert not extra.any() and not terrain[408:416].any()

    # Both the ring and the ascending enemy can overlap the emerging
    # enemy. Give their nine inks the same indices on lines 0 and 2.
    # The sky is disjoint from the sand and follows the permutation.
    cells=np.frombuffer(out,'>u2',304*28,136+640*32)
    assert set(cells[cells>>13==0]&2047)==set(range(38))
    assert np.all((cells[cells>>13==1]&2047)>=38)
    slots=[0,6,7,8,9,10,11,14,12,1,2,3,4,5,13,15]
    def convert(block,lut):
        tab=np.array(lut,dtype='u1')
        block[:]=(tab[block>>4]<<4)|tab[block&15]
    for block in (terrain[:38],art[:8],art[-72:-8]):
        convert(block,slots)
    for row in (room[0],locked[0]):
        row[slots]=row.copy()

    # Keep both hot bases on sand D/E/F throughout the encounter.
    assert np.array_equal(art[8:12],art[-4:]) and np.array_equal(art[16:20],art[-8:-4])
    assert set(art[-8:].tobytes().hex())==set('0679')
    terrain[408:416]=art[-8:]
    convert(terrain[408:416],[0,0,0,0,0,0,14,15,0,13,0,0,0,0,0,0])
    locked[1,13:]=room[2,[9,6,7]]

    # USA room 28, CRAM 1 at $6988 and $12E08. Each pair is a sky
    # and a body line. The emerging PCE tops keep their own colors,
    # including their old damage response. Their index 8 moves to 1.
    extra[1]=[0x442,0x020,0x240,0x260,0x480,0x4c0,0x004,0x028,
              0x24a,0x222,0x444,0x666,0x888,0xaaa,0x000,0xeee]
    extra[3]=[0x442,0x006,0x008,0x20a,0x22c,0x44e,0x004,0x028,
              0x24a,0x204,0x226,0x448,0x66a,0x88c,0x000,0xaae]
    inks=[1,2,3,4,5,11,12,13,15]
    assert np.array_equal(extra[1,inks],locked[0,inks])
    for top in (art[12:16],art[20:24]):
        assert set(top.tobytes().hex())==set('023458cdf')
        convert(top,[*range(8),1,*range(9,16)])
    for target,source in ((extra[0],room[2]),(extra[2],extra[3])):
        target[:]=locked[0]
        target[[1,2,3,4,5,12,13,15]]=source[[8,2,3,4,5,12,13,15]]
    return bytes(out)


def build(s,r,b,bat):
    name=f'phase4{"abc"[(s-544)//40]}{r}'
    bat=bat.copy()
    heights=terrain(s,r,bat)
    tiles,lines,codes=encode_tiles(b,bat,{544:{2,3},584:{1,4},624:{0}}[s])
    assert len(tiles)<=640
    front=[]
    rear=[]
    for x in range(len(heights)):
        for y,row in enumerate(bat[4:]):
            word=int(row[x])
            # The foreground follows the player. The distant layers repeat
            # the actual sky or ice wall and scroll at half the camera rate.
            if s==544:
                far=y<3 and word>>12 in (0,4)
            elif s==584:
                far=y<12
            else:
                far=word>>12==2 or word==0x101
            front.append(0 if far else codes[word])
            if x<len(heights)//2+16:
                source=int(row[x])
                if s==624 and source>>12!=2:
                    source=0x101
                rear.append(codes.get(source,0))
    actors=(OUT/'stage4a_hw2_pal.bin').read_bytes()[64:96]+(OUT/'stage4a_sprite_pal.bin').read_bytes()[:32]
    if s!=544:
        # Use the stage-local enemy colors on MD line 2.
        bank=1124
        actors=struct.pack('>16H',*(pce_color_to_md(int(v)) for v in
            np.frombuffer(b[bank:bank+32],'<u2')))+actors[32:]
        assert len(tiles)<=(448 if s==584 else 640)
    data=struct.pack('>HHHH',len(heights)*8,s,r,63)
    data+=b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)+actors
    data+=b''.join(tiles).ljust(640*32,bytes(1))
    data+=struct.pack(f'>{len(front)+len(rear)}H',*front,*rear)+bytes(heights.astype('u1'))
    assert len(data)==8+128+640*32+2*(len(front)+len(rear))+len(heights)
    if s in (544,584):
        data+=cemetery(b,r,s==584)
        if s==584 and r==2:
            from pack_iceboss import alternate_frames
            frames,tileset=alternate_frames(b,(*range(75,85),*range(91,99)))
            assert len(tileset)==124 and b[0x9dc]==8
            src=156+19*8
            data+=struct.pack('>HBB',16*b[0x980]+8,b[src+16],b[src+18])
            rising,extra=alternate_frames(b,(99,100,103,104),448)
            assert len(extra)==6
            data+=b''.join(frames+rising)+b''.join(extra+tileset)
            data=guard_palettes(guard_body(guard_projectiles(data)))
    else:
        data+=cemetery(b,r,ice=True)
        if r==0:
            data+=cave_walls()
    (OUT/f'{name}.bin').write_bytes(data)
    print(name,len(data),len(tiles),'tiles',int(heights[5]),int(heights[-3]))


if __name__=='__main__':
    for spec in rooms():
        build(*spec)
