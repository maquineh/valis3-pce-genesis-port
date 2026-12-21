"""Build the full waterfall foreground and one-way contact grid from STG2A."""
from pack_phase4 import ROOT, OUT, read_mode1_user_sectors, bg_tile_pixels
import numpy as np


def generate(out=OUT):
    raw=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),344,40)
    a=np.load(ROOT/'build/phase2/344-1.npy')
    assert a.shape==(320,32)
    crest=np.load(ROOT/'build/phase2/344-2.npy')
    a=np.vstack((a,crest))
    front=np.zeros(a.shape,dtype='>u2')
    grid=np.zeros((320,32),dtype='u1')
    from pce2md import pce_color_to_md
    pal=np.fromfile(OUT/'stage2a2_state_pal.bin','>u2')
    def diff(a,b):
        return sum(((int(a)>>shift&7)-(int(b)>>shift&7))**2 for shift in (1,5,9))
    sky=[pce_color_to_md(int(v)) for v in np.frombuffer(raw[644:676],'<u2')]
    lut=[min(range(1,16),key=lambda i:diff(v,pal[i])) for v in sky]
    tiles=[]
    for word in np.unique(a):
        w=int(word)
        if w in range(0x32e0,0x32e4) or w in range(0x32f0,0x32f4):
            continue
        pos=0x6000+((w&4095)-256)*32
        pixels=np.array(bg_tile_pixels(raw[pos:pos+32]),dtype='u1')
        if w>>12 in (2,3):
            pixels[pixels<=5]=0
        else:
            pixels=np.array(lut,dtype="u1")[pixels] if w>>12==1 else np.full((8,8),5,"u1")
        if not pixels.any():
            continue
        tile=(pixels[:,::2]*16+pixels[:,1::2]).tobytes()
        if tile not in tiles:
            tiles.append(tile)
        front[a==w]=1088+tiles.index(tile)
    a=a[:320]
    # The leafy trim is one tile above the walkable rock.
    for y,x in zip(*np.where((a>=0x225c)&(a<=0x225f))):
        grid[y+1,x]=1
    for y,x in zip(*np.where((a==0x224c)|(a==0x224d))):
        grid[y+1,x]=1
    grid[22,8:]=1
    grid[312,:28]=1
    for left,right,start,slope in [(96,160,960,1),(96,224,1952,-1),(32,160,2016,1)]:
        for x in range(left,right,8):
            h=start+slope*((x-left+4)//2)
            grid[h//8,x//8]=1+h%8
    assert len(tiles)<=192
    (out/'falls.bin').write_bytes(front[:320].tobytes()+grid.tobytes()+b''.join(tiles).ljust(192*32,b'\0')+front[320:].tobytes())
    print(len(tiles),np.count_nonzero(grid))


if __name__=='__main__':
    generate()
