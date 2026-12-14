"""Pack the native rooftop rescue SAT after the first boss."""
import struct
from pack_stg1a_rooftops import ROOT, GFX, capture, pack_sprite, decode_sprite

def main():
    tiles=bytearray()
    with (ROOT/'build/stg1a-rooftops-20261212/descent27/live.bin').open('rb') as stream:
        for frame,patterns in [(6000,(600,612)),(6104,(606,636)),(6176,(656,))]:
            v,s,p,_=capture(stream,frame)
            for t in patterns:
                flags=next(h for x,y,k,h in s if k==t and y>32 and x>160)
                tiles.extend(pack_sprite(decode_sprite(v,t,flags,high_byte_first=True)))
    assert len(tiles)==40*32
    (GFX/'stage1a_rescue.bin').write_bytes(tiles+struct.pack('>16H',*p[288:304]))

if __name__=='__main__':
    main()
