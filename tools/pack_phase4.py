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
    else:
        data+=cemetery(b,r,ice=True)
        if r==0:
            data+=cave_walls()
    (OUT/f'{name}.bin').write_bytes(data)
    print(name,len(data),len(tiles),'tiles',int(heights[5]),int(heights[-3]))


if __name__=='__main__':
    for spec in rooms():
        build(*spec)
