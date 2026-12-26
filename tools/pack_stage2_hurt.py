"""STG2A Yuko hurt animation, descriptors from the stage, patterns from track 2."""
import struct
from pack_stage_state import ROOT, OUT, STEM, load, components
from pack_phase4 import read_mode1_user_sectors
from rom_provenance import RomProvenance as R


def generate():
    native = load(ROOT/(STEM+'.mc0'))
    assert native['MPR'][2:7] == bytes([128,129,130,133,131])
    track = (ROOT/'build/extracted/data/track_02.bin').read_bytes()
    bank = read_mode1_user_sectors(track, R.STAGE_SECTORS['STG2A']+36, 4)
    assert bank == native['CDRAM'][0x8000:0xa000]
    art = read_mode1_user_sectors(track, R.STG2A_YUKO//2048, 8)
    vram = native['VRAM']
    data = bytearray()
    for pose, height in [(25,48),(23,32),(22,32),(8,32)]:
        ptr = struct.unpack_from('<H',bank,R.PLAYER_FRAME_POINTERS+2*pose)[0]-0xa000
        parts = []
        for n in range(bank[ptr]):
            flags,y,x,pattern = struct.unpack_from('<BbbH',bank,ptr+1+n*5)
            start = (pattern-640)*64
            size = 128*(1+(flags&1))*(1+(flags>>4))
            assert art[start:start+size] == vram[pattern*64:pattern*64+size]
            parts.append((x+16,y+height,pattern,flags<<8))
        print(pose,hex(ptr+0xa000),parts)
        data.extend(components(vram,parts,32,height))
    assert len(data)==72*32
    (OUT/'stage2_hurt.bin').write_bytes(data)


if __name__ == '__main__':
    generate()
