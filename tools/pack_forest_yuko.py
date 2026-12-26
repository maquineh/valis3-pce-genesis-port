"""STG2B Yuko and HUD from the local PCE gameplay replay, zero-based frames."""
import argparse
import struct
from pathlib import Path

from pack_stage_state import OUT, PLAYER_POSES, components, packed, pce_color_to_md
from pack_late_rooms import distance
from pce_gfx import bg_tile_pixels
from pce_state import parse


def replay(folder, core, bios_dir, cue, state):
    """Run the Mednafen transition save on Beetle PCE, using only pad inputs."""
    from pce_input_oracle import Core, decompress
    machine = Core(core, bios_dir, cue)
    folder.mkdir(parents=True, exist_ok=False)
    try:
        machine.load_state(decompress(state))
        with (folder/'hud').open('wb') as hud:
            for n in range(254):
                machine.mask = 8 if n in (3,4) else 1 if 147<=n<=149 else 0
                machine.lib.retro_run()
                data = machine.state()
                offset,_,_ = parse(data)['VRAM']
                hud.write(data[offset+49*128:offset+54*128])
                if 145<=n<=174:
                    (folder/f'{n}.bin').write_bytes(data)
    finally:
        machine.close()


def check_gauge(folder):
    # STG2B HUD is at BAT rows 49..53. Check both halves and the point.
    raw = (folder/'hud').read_bytes()
    for tick in range(44):
        for row in range(2):
            off = (147+tick)*640+(3+row)*128+10
            full = 0x6763+16*row
            expected = [full if k<tick//4 else full+1+(tick%4 if k==tick//4 else 0)
                        for k in range(10)]
            expected.append(full+5+max(0,tick-40))
            assert list(struct.unpack_from('<11H',raw,off))==expected,(tick,row)
    times = [raw[n*640+438:n*640+444:2] for n in range(254)]
    assert times[192]==b'394' and times[252]==b'393'
    assert times[191]==b'395' and times[251]==b'394'


def read_frame(folder, n):
    data = (folder / f'{n}.bin').read_bytes()
    return {k: data[i:i+size] for k, (i, size, _) in parse(data).items()}


def convert(folder, out):
    # TJCD0009, STG2B. RUN at 3..4 selects Yuko. II at 147..149.
    check_gauge(folder)
    s = read_frame(folder, 153)
    assert b'STG2B' in s['CDRAM'] and s['MPR'][2:6] == bytes([128,129,130,133])
    colors = [pce_color_to_md(c) for c, in struct.iter_unpack('<H', s['color_table'])]
    pal = struct.pack('>16H', *colors[336:352])
    assert pal == (OUT/'stage2_state_pal.bin').read_bytes()[96:]
    cd = s['CDRAM']
    poses = []
    for ptr in PLAYER_POSES:
        parts = []
        for i in range(cd[ptr]):
            flags,y,x,pattern = struct.unpack_from('<BbbH',cd,ptr+1+5*i)
            parts.append((x+16,y+48,pattern,flags<<8))
        poses.append(components(s['VRAM'],parts,64,48))

    # SAT registration: sprite origin (48,216) at the stationary attack.
    # Palette 6 is the separate travelling wave, not part of Yuko.
    for first,last in [(147,150),(151,154),(155,157),(158,169)]:
        for frame in range(first,last+1):
            live = read_frame(folder,frame)
            pieces = [(x-48,y-216,p,attr) for y,x,p,attr in
                      struct.iter_unpack('<4H',live['SAT']) if y<300 and attr&15==5]
            pixels = components(live['VRAM'],pieces,64,48)
            if frame==first:
                poses.append(pixels)
            assert pixels==poses[-1], frame
    assert poses[3]==poses[10]
    poses[3] = poses.pop(10)
    hud = bytearray()
    line = struct.unpack('>16H',(OUT/'stage2b_state_pal.bin').read_bytes()[32:64])
    for base,count,bank in [(0x730,10,5),(0x763,9,6),(0x773,9,6)]:
        for tile in range(base,base+count):
            src = s['VRAM'][32*tile:32*(tile+1)]
            lut = [0]+[min(range(1,16),key=lambda j:distance(colors[bank*16+k],line[j]))
                       for k in range(1,16)]
            hud.extend(packed([lut[v] for row in bg_tile_pixels(src) for v in row]))
    assert len(hud)==28*32 and len(poses)==12
    # Reuse the common nine poses only after byte-for-byte verification.
    assert b''.join(poses[:9]) == (OUT/'stage2_state_actors.bin').read_bytes()[:9*1536]
    (out/'forest_yuko.bin').write_bytes(b''.join(poses[9:]))
    (out/'forest_gauge.bin').write_bytes(hud)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('replay',type=Path)
    parser.add_argument('--capture',type=Path,nargs=4,metavar=('CORE','BIOS_DIR','CUE','STATE'))
    parser.add_argument('--out',type=Path,default=OUT)
    args=parser.parse_args()
    if args.capture:
        replay(args.replay,*args.capture)
    args.out.mkdir(parents=True,exist_ok=True)
    convert(args.replay,args.out)
