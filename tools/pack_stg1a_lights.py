"""Repack STG1A roof backgrounds without merging pixels that cycle independently."""
from pathlib import Path
import numpy as np
from pack_stg1a_rooftops import GFX, ROOT, capture, rgb, bg_tile_pixels, packed

def build(stream):
    colors_md=np.fromfile(GFX/'stage1a_roof_pal.bin',dtype='>u2')
    # Unused by the HUD, guards, sign and flyers. Preserve the lit roof edge.
    colors_md[1+32+6]=0x466
    (GFX/'stage1a_lit_pal.bin').write_bytes(colors_md.tobytes())
    pal=rgb(colors_md[1:].reshape(4,16))
    pal[:,0]=0
    _,_,colors,_=capture(stream,2112)
    # Line 0: night sky, three flashing channels, windows, NEC and its red border.
    ramps={0:[0,0,1,2,3,3,5,5,5,5,5,5,5,1,4,5],
           4:[0,15,0,0,0,0,6,7,8,9,10,11,12,13,14,14]}
    tiles={}
    entries=[]
    for n in range(2080,3896,8):
        v,_,_,camera=capture(stream,n)
        bat=np.frombuffer(v,dtype='<u2').reshape(-1,64)
        for col in range(len(entries)//22,(camera+256)//8):
            for word in bat[7:29,col%64]:
                bank=int(word)>>12
                addr=(int(word)&4095)*32
                pixels=np.array(bg_tile_pixels(v[addr:addr+32]))
                if bank in ramps:
                    line=0
                    mapped=np.array(ramps[bank])[pixels]
                else:
                    line=2
                    src=rgb(colors[bank*16:bank*16+16])
                    mapped=(((src[:,None,:]-pal[line])**2).sum(-1).argmin(1))[pixels]
                tile=bytes(packed(mapped.flatten().tolist()))
                index=tiles.setdefault(tile,len(tiles))
                entries.append((line<<13)|index)
    print('roof patterns',len(tiles))
    assert len(entries)==256*22 and len(tiles)<=338
    (GFX/'stage1a_lit_map.bin').write_bytes(np.array(entries,dtype='>u2').tobytes())
    (GFX/'stage1a_lit_tiles.bin').write_bytes(b''.join(tiles).ljust(338*32,b'\0'))
    # Move the sword gauge and star to the fixed player palette.
    hud=np.fromfile(GFX/'stage1a_room3_hud.bin',dtype='>u2')
    base=bytearray((GFX/'stage1a_state_tiles.bin').read_bytes()[615*32:640*32])
    lut=((pal[0,:,None,:]-pal[3])**2).sum(-1)
    lut[:,0]=9999
    trans=lut.argmin(1)
    trans[0]=0
    def recolor(data):
        return bytes((int(trans[b>>4])<<4)|int(trans[b&15]) for b in data)
    for t in set(hud[(hud&0x6000)==0]):
        offset=(int(t)-615)*32
        assert 0<=offset<len(base)
        base[offset:offset+32]=recolor(base[offset:offset+32])
        hud[hud==t]|=0x6000
    star=(GFX/'stage1a_roof_actions.bin').read_bytes()[36*32:40*32]
    (GFX/'stage1a_lit_hud.bin').write_bytes(hud.tobytes()+base+recolor(star))

if __name__=='__main__':
    with (ROOT/'build/stg1a-rooftops-20261212/boss1/live.bin').open('rb') as f:
        build(f)
