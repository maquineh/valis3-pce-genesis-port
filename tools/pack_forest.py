"""Pack STG2B forest and lake after probe_phase2.py and probe_phase2_floor.py."""
import json
import struct
import numpy as np
from pack_stage_state import pack_sprite
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,actor_tiles,encode_tiles,pce_color_to_md


def forest_tiles(block, bat, colors):
    """Keep the .mc2 HUD and both sprite palettes intact across all 12 pages."""
    from pce_gfx import bg_tile_pixels
    from pack_late_rooms import distance
    lines = np.frombuffer(colors, '>u2').reshape(4, 16).tolist()
    source = [pce_color_to_md(int(v)) for v in np.frombuffer(block[612:1124], '<u2')]
    tiles, codes = [bytes(32)], {}
    for word in map(int, np.unique(bat)):
        offset = 0x6000 + ((word & 4095) - 256) * 32
        assert 0x6000 <= offset <= len(block) - 32
        pixels = [k for row in bg_tile_pixels(block[offset:offset+32]) for k in row]
        base = (word >> 12) * 16
        def fit(line):
            errors, indices = {}, {}
            for k in set(pixels):
                errors[k], indices[k] = min((distance(source[base+k], line[j]), j)
                                             for j in range(1, 16)) if k else (0, 0)
            return sum(errors[k] for k in pixels), [indices[k] for k in pixels]
        _, bank, indices = min((cost, bank, idx) for bank, line in enumerate(lines)
                                   for cost, idx in [fit(line)])
        tile = bytes(a*16+b for a,b in zip(indices[::2], indices[1::2]))
        if tile not in tiles:
            tiles.append(tile)
        codes[word] = (bank << 13) | tiles.index(tile)
    return tiles, lines[:2], codes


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
    # The .mc2 snapshot has Cham active. Live Yuko VCE 336..351 in
    # STG2B matches the coast palette (verified by pack_forest_yuko.py).
    colors=colors[:96]+(OUT/'stage2_state_pal.bin').read_bytes()[96:]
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
            # Mednafen STG2B: BAT row 7 immediately follows the five HUD rows.
            # Keep the original tree and ground columns registered on one plane.
            front = np.zeros_like(front)
            front[5:] = a[7:30]
            rear = np.zeros((28, cols//2+16), dtype=a.dtype)
            tiles,lines,codes = forest_tiles(block, front[5:], colors)
            # High-priority black on B masks sprites under the transparent
            # parts of the window. Palette 2, index 14 is opaque black.
            assert colors[92:94] == bytes(2)
            rear[:5] = 0xffff
            codes[0xffff] = 0xc000 | len(tiles)
            tiles.append(bytes([0xee])*32)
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
