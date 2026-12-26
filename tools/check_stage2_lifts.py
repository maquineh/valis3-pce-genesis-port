"""Verify STG2A lift travel and contacts against the local TJCD0009 block."""
from probe_stage2_walls import capture,call_source,setup,write_work,player_position


def check():
    e=capture((344,1,0,7))
    def axis(addr,i):
        return ((e.read(addr+i)+e.read(addr+i+16))*256+
                e.read(addr+i+64)+e.read(addr+i+80))&65535
    half=0
    direction=1
    for t in range(645):
        for i,(x,y) in enumerate(((48,1552),(128,1280),(192,1008))):
            assert axis(0xa044,i)==16*x
            assert axis(0xa03c,i)==16*(y+512)+8*half
        assert call_source(e,0x53f1)[0]
        half+=direction
        if half in (-65,96):
            direction=-direction
    e=capture((344,1,0,7))
    for dx in (-30,-29,0,29,30):
        for dy in (-4,-3,0,7,8):
            setup(e,1,128+dx,1280+dy)
            write_work(e,0x24a0,4)
            assert call_source(e,0x5259)[0]
            landed=e.read(0x24a0)==0
            assert landed==(abs(dx)<30 and -4<dy<8),(dx,dy,landed)
            if landed:assert player_position(e)[1]==1792*16
    print('3 lifts x 645 updates, 25 contact cases')


if __name__=='__main__':
    check()
