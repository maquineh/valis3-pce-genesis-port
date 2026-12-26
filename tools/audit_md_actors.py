"""T254: verify assembled actor banks against the supplied USA cart and T253b."""
import csv
import struct
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pack_md_backgrounds import GFX, ROOMS, actor_words, adapt, rooms
from audit_md_shades import BASE, rgb


def audit(rom):
    table = list(rooms(rom))
    discs = {(v,t):(BASE/f't{t}-{v}/valis3.iso').read_bytes()
             for v in ('NTSC','PAL') for t in ('253b','254')}
    for name in ('phase4a0','phase4a1','phase4b0','phase4b1','phase4b2',
                 'stage2_state_pal','stage2a2_state_pal'):
        data = (GFX/(name+'.bin')).read_bytes()
        assert all(data in iso for iso in discs.values()), name
    rows = []
    for name in [*ROOMS,'lake_cham','keep_valna','glames']:
        data = (GFX/(name+'.bin')).read_bytes()
        start, new = actor_words(name,rom,table,entry=True)
        old = struct.unpack_from(f'>{len(new)}H',data,start)
        if name in ROOMS:
            pos, bg = adapt(name, table[ROOMS[name]][3])
            data = data[:pos]+struct.pack('>32H',*bg)+data[start:]
        updated = data[:start]+struct.pack(f'>{len(new)}H',*new)+data[start+2*len(new):]
        for (v,t),iso in discs.items():
            assert (updated if t=='254' else data) in iso, (v,t,name)
        for i in range(0,len(new),16):
            hero = i==16 or name in ('lake_cham','keep_valna')
            offset = 0x31de if hero else table[ROOMS.get(name,24)][2]
            ref = struct.unpack_from('>16H',rom,offset)
            a,b = old[i:i+16],new[i:i+16]
            assert all(x==y or y in ref[1:] for x,y in zip(a,b))
            rows.append((name,3 if hero else 2,offset,ref,a,b))
    roof = (GFX/'stage1a_roof_boss_pal.bin').read_bytes()
    assert all(roof in disc for disc in discs.values())
    offset = table[25][2]
    ref = struct.unpack_from('>16H',rom,offset)
    bank = struct.unpack('>16H',roof)
    assert bank[1:] == ref[1:]
    rows.append(('stage1a_roof_boss_pal',2,offset,ref,bank,bank))
    grid = Image.new('RGB',(1260,94+34*len(rows)),'#101926')
    draw = ImageDraw.Draw(grid)
    font = ImageFont.truetype('consola.ttf',15)
    def label(x,y,s,color='white'):
        draw.text((x,y),s,font=font,fill=color)
    label(16,12,'T254  /  ATORES     2 = inimigos ou chefe     3 = personagem     |     15 cores opacas por linha em ordem de índice     |     PAL + NTSC','#88efce')
    for x,title in zip((16,328,640,952),('Recurso / linha / ROM','Mega Drive USA','T253b','T254  /  traço = alteração')):
        label(x,51,title)
    with open('build/actors254.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow('asset line offset index cart_at_index old new'.split())
        for j,(name,line,offset,ref,a,b) in enumerate(rows):
            y=82+j*34
            label(16,y,f'{name:31} {line} {offset:04X}')
            for k,bank in enumerate((ref,a,b)):
                for i in range(1,16):
                    x=328+312*k+20*(i-1)
                    draw.rectangle((x,y,x+18,y+20),rgb(bank[i]))
                    if k==2:
                        w.writerow([name,line,hex(offset),i,*[f'{c[i]:03X}' for c in (ref,a,b)]])
                        if a[i]!=b[i]:
                            draw.rectangle((x,y+23,x+18,y+24),'#88efce')
    grid.save('build/palettes254.png')
    print(len(rows),sum(x!=y for *_,a,b in rows for x,y in zip(a,b)),
          sum(a!=tuple(b) for *_,a,b in rows))


if __name__=='__main__':
    audit(Path(sys.argv[1]).read_bytes())
