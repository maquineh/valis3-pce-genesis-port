"""Compress the complete STG2A shoreline and both probed support layers."""
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,bg_tile_pixels
import numpy as np
import json


def generate(out=OUT):
    cache=ROOT/'build/phase2'
    raw=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),344,40)
    bat=np.load(cache/'344-0.npy')
    assert bat.shape==(64,384)
    tiles=[]
    front=np.zeros_like(bat,dtype='>u2')
    for k in np.unique(bat):
        pos=0x6000+(int(k)-256)*32
        pix=np.array(bg_tile_pixels(raw[pos:pos+32]),'u1')
        # Zero is the dark rock outline on the PCE, not transparent sky.
        if 0x180 <= k < 0x200:
            pix[pix==0]=10
        pix[(pix<=4)|(pix==15)]=0
        if not pix.any():
            continue
        tile=(pix[:,::2]*16+pix[:,1::2]).tobytes()
        if tile not in tiles:
            tiles.append(tile)
        front[bat==k]=640+tiles.index(tile)
    assert len(tiles)<=146  # 786..815 wounded guard, 816..919 plants and seeds
    layers=np.array([json.loads((cache/f'344-0-{i}.json').read_text()) for i in (0,1)],dtype='>u2')
    layers[1,layers[1]!=0]+=256
    # The first step of the cliff is above the starting height of the lower probe.
    layers[1,156:160]=288
    # Narrow treads sit between the two probe origins.
    mid=np.zeros(384,dtype='>u2')
    mid[236:248]=256
    mid[224:238]=288
    # STG2A pages 9 and 10. A second drop from local y=100 reaches
    # the shelves beneath the guard, hidden by the first y=48 probe.
    mid[308:315]=432
    mid[315:327]=384
    layers[0,241:248]=256
    layers[1,240:246]=336
    layers[0,247]=256
    layers[0,248:263]=0
    layers=np.concatenate((layers,mid[None,:])).astype('>u2')
    data=b''.join(tiles).ljust(320*32,b'\0')+layers.tobytes()+front.T.tobytes()
    (out/'coast_full.bin').write_bytes(data)
    print(len(tiles),len(data))


if __name__=='__main__':
    generate()
