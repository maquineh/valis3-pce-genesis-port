"""Pack the STG2A2 vertical waterfall from supplied PC Engine states."""
import numpy as np
from pack_stage_state import ROOT, STEM, OUT, load, packed, pack_sprite, component_pixels
from pce_gfx import bg_tile_pixels
from pce2md import pce_color_to_md

# World-space contact tops in pixels. Last field marks the solid base.
LEDGES = [(0,224,472),(160,224,408),(64,128,376),(32,96,312),
          (32,96,248),(144,208,248),(160,224,200),(64,128,168),
          (192,224,136),(128,240,88)]


def generate(out=OUT):
    fall = load(ROOT/'states'/(STEM+'.mc1'))
    coast = load(ROOT/(STEM+'.mc0'))
    vram = fall['VRAM']
    colors = np.array([pce_color_to_md(int(i)) for i in
                       np.frombuffer(fall['color_table'],'<u2')]).reshape(32,16)
    pal = np.fromfile(OUT/'stage2_state_pal.bin','>u2').reshape(4,16)
    pal[0] = colors[2]
    # Preserve the palette index used by the unmodified stage HUD.
    art = (OUT/'stage2_state_tiles.bin').read_bytes()
    hud = np.fromfile(OUT/'stage2_state_hud.bin','>u2')
    tiles = [art[i:i+32] for i in range(0,32*(1+max(hud & 2047)),32)]
    def tile(idx, water=False):
        pixels = np.array(bg_tile_pixels(vram[idx*32:idx*32+32]))
        if water:
            pixels = np.array([1,5,5,5,5,1,2,3,4,5,10,11,12,13,14,5])[pixels]
        else:
            pixels[pixels <= 5] = 0
        data = packed(pixels.ravel().tolist())
        if data not in tiles:
            tiles.append(data)
        return tiles.index(data)

    bg = np.array([[tile(0x2e0+16*(y%2)+(x+2*(x//4))%4,True)
                    for x in range(32)] for y in range(64)])
    fg = np.zeros_like(bg)
    for y in range(64):
        side = 0 if (y//12)%2 else 31
        for i in range(1+(y%12)//4):
            fg[y,side-i if side else i] = tile(0x258+(i%2)+16*(y%2))
    for left,right,top in LEDGES:
        for x in range(left//8,right//8):
            k = 0 if x==left//8 else 3 if x==right//8-1 else 1+x%2
            r = top//8
            fg[r-1,x] = tile(0x25c+k)
            fg[r,x] = tile(0x278+k)
            fg[r+1,x] = tile(0x288+k)
            if top in (472,88):
                for row in range(r+2,min(r+5,64)):
                    fg[row,x] = tile(0x258+x%2+16*(row%2))
    assert len(tiles)==61  # stage2a2_state.c DMA length
    # Keep the beginning of the actor catalogue identical to STG2A.
    actors = bytearray((OUT/'stage2_state_actors.bin').read_bytes())
    assert len(actors)==896*32
    # STG2A frames 58..60 and 62..64, followed by seeds 65 and 66.
    remap=np.array([0,10,11,12,6,7,6,4,2,1,7,8,9,13,14,15])
    for pattern in (528,560,592,536,568,600):
        plant=component_pixels(coast['VRAM'],[(0,0,pattern,0x1100)],32,32)
        actors.extend(pack_sprite(remap[plant].tolist()))
    for pattern in (552,554):
        seed=component_pixels(coast['VRAM'],[(0,0,pattern,0)],16,16)
        actors.extend(pack_sprite(seed))
    # Frames 43..46. The narrow vertical forms use the shared warm ramp.
    for pattern in (624,632):
        leap=component_pixels(coast['VRAM'],[(0,0,pattern,0x1100)],32,32)
        actors.extend(pack_sprite(remap[leap].tolist()))
    for pattern in (616,618):
        drift=component_pixels(coast['VRAM'],[(0,0,pattern,0x1000)],16,32)
        actors.extend(pack_sprite(np.array([0]*9+[11,7]+[0]*5)[drift].tolist()))
    assert len(actors)==1048*32
    (out/'stage2a2_state_tiles.bin').write_bytes(b''.join(tiles))
    (out/'stage2a2_state_actors.bin').write_bytes(actors)
    pal.astype('>u2').tofile(out/'stage2a2_state_pal.bin')
    np.concatenate((hud,fg.ravel(),bg.ravel())).astype('>u2').tofile(out/'stage2a2_state_maps.bin')
    import json
    (out/'stage2a2_state.json').write_text(json.dumps(dict(tiles=len(tiles),screen_cols=32,
        screen_rows=64,hud_rows=5,maps_bytes=8512,tiles_bytes=32*len(tiles),
        pal_bytes=128,actor_bytes=len(actors),platforms=LEDGES),indent=2)+chr(10))
    print(len(tiles),len(set(pal[:,1:].flat)|{0}))


if __name__=='__main__':
    generate()
