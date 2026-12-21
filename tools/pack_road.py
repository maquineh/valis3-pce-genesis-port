"""Build STG3B from the two maps recovered by probe_phase3b.py."""
import struct
import numpy as np
from pack_phase4 import ROOT,OUT,read_mode1_user_sectors,actor_tiles,encode_tiles,pce_color_to_md


def level(x):
    return 2000-max(0,min(3104,x-336))//2


def trial_bursts(palette):
    """Compose the resident $25 effect from the local stage checkpoint."""
    from probe_phase4_floor import parse,decompress,make_system,SYSCARD
    from probe_castle_actors import call
    from render_pce_state import decode_sprite
    from pack_stage_state import pack_sprite
    state=parse(decompress(str(ROOT/'states/stg3a_additional.mc4')))
    e=make_system(state,SYSCARD.read_bytes())
    call(e,0x418a)
    def rgb(c):
        return np.array([(c>>shift)&14 for shift in (0,4,8)])
    available=np.array([rgb(c) for c in struct.unpack('>16H',palette)[1:]])
    colors=np.frombuffer(state['color_table'][2],'<u2')[416:432]
    lut=[0]+[1+np.argmin(((available-rgb(pce_color_to_md(int(c))))**2).sum(axis=1)) for c in colors[1:]]
    data=bytearray()
    for f in range(86,91):
        ptr=e.read(0xa4f6+2*f)+256*e.read(0xa4f7+2*f)
        canvas=np.zeros((40,32),dtype='u1')
        for j in reversed(range(e.read(ptr))):
            flags,y,x,pattern=struct.unpack('<BbbH',bytes(e.read(ptr+1+5*j+k) for k in range(5)))
            pixels=np.asarray(decode_sprite(e.vram,pattern,flags<<8,high_byte_first=True))
            h,w=pixels.shape
            area=canvas[y+16:y+16+h,x+16:x+16+w]
            np.copyto(area,np.asarray(lut,dtype='u1')[pixels],where=pixels!=0)
        assert canvas.any()
        data.extend(pack_sprite(canvas.tolist()))
    assert len(data)==100*32
    return data


def build():
    block=read_mode1_user_sectors((ROOT/'build/extracted/data/track_02.bin').read_bytes(),504,40)
    a,gate=[np.load(ROOT/f'build/phase3b/room{i}.npy') for i in range(2)]
    # Unloaded PCE map cells retain the initializer's scratch value.
    a[a==0xe720]=0x1208
    bg=np.full((64,256),0x1208,dtype='u2')
    fg=np.zeros((64,480),dtype='u2')
    for x in range(480):
        top=level(x*8)//8-40
        for y in range(top,top+64):
            word=int(a[y,x]) if 0<=y<256 else 0x1208
            if word in (0x1208,0x1218) or 0x1288<=word<=0x12ab:
                continue
            fg[y%64,x]=word
    # Repeat only complete cloud shapes extracted from the PCE sky.
    for x in range(40,190,19):
        for row in (-10,7):
            y=level(16*x)//16+row
            bg[y%64,x:x+8]=np.arange(0x1288,0x1290)
            bg[(y+1)%64,x:x+8]=np.arange(0x1298,0x12a0)
    raw=np.hstack((fg,bg,gate))
    raw[raw==0]=0x1208
    tiles,lines,codes=encode_tiles(block,np.vstack((raw[:4],raw)),{1,3})
    assert len(tiles)<=384
    # The climb shades only the opaque sky color, leaving stars and bridge intact.
    assert lines[1][1]==0xe84 and tiles[codes[0x1208]&2047]==bytes([0x11])*32
    pal=b''.join(struct.pack('>16H',*(line+[0]*(16-len(line)))) for line in lines)
    pal+=struct.pack('>16H',*(pce_color_to_md(int(v)) for v in np.frombuffer(block[1156:1188],'<u2')))
    pal+=(OUT/'stage3a_state_actor_pal.bin').read_bytes()[96:128]
    # Each visible column uses a 64-row strip indexed by (world_y/8)&63.
    data=struct.pack('>H',63)+pal+b''.join(tiles).ljust(384*32,bytes(1))
    for plane in (fg,bg,gate):
        data+=np.array([codes[int(w)] if w else 0 for w in plane.T.flat],dtype='>u2').tobytes()
    (OUT/'road.bin').write_bytes(data)
    hero=(OUT/'castle_actors.bin').read_bytes()
    sprites=actor_tiles(504,block)
    actors=hero[:192*32]+sprites[:332*32]+hero[-32:]
    from render_pce_state import word
    cd=bytes(0xa000)+block[:0x6000]
    timing=bytearray()
    for address,duration in [(0xa774,26),(0xa778,4)]:
        ptr=word(cd,address)
        start=len(timing)
        for i in reversed(range(cd[ptr])):
            length,frame=cd[ptr+1+2*i:ptr+3+2*i]
            assert 0x29<=frame<=0x34
            timing.extend([frame-0x29]*length)
        assert len(timing)-start==duration
    assert len(sprites)==(332+156)*32
    print(len(data),len(tiles),len(actors)//32)
    assert len(actors)==525*32
    guards=actor_tiles(504,block,trial=True)
    assert len(guards)==208*32
    (OUT/'road_sprites.bin').write_bytes(actors+sprites[332*32:]+timing+guards+trial_bursts(pal[-32:]))


if __name__=='__main__':
    build()
