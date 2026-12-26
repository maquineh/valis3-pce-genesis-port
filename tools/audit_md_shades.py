"""Audit the T252 collisions against the cartridge and the two assembled discs."""
import argparse
import csv
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pack_md_backgrounds import GFX, ROOMS, SHADES, adapt, rooms, verify_shades

BASE = Path('build/stg1a-rooftops-20261212')


def rgb(c):
    return tuple(round(((c >> shift) & 14)*255/14) for shift in (0,4,8))


def read_line(iso, data, start):
    # Both builds embed the two background lines between unchanged data.
    tail = data[start+64:]
    at = iso.find(tail)
    while at >= start+64:
        if iso[at-start-64:at-64] == data[:start]:
            yield struct.unpack_from('>32H', iso, at-64)
        at = iso.find(tail, at+1)


def audit(rom, out):
    verify_shades(rom)
    table = list(rooms(rom))
    discs = {(v,t):(BASE/f't{t}-{v}/valis3.iso').read_bytes()
             for v in ('NTSC','PAL') for t in ('252b','253b')}
    for name in ('phase4a0','phase4a1','phase4b0','phase4b1','phase4b2',
                 'stage2_state_pal','stage2a2_state_pal'):
        data = (GFX/(name+'.bin')).read_bytes()
        assert all(data in iso for iso in discs.values()), name
    rows = []
    for (name,line), fixes in sorted(SHADES.items()):
        data = (GFX/(name+'.bin')).read_bytes()
        start, new = adapt(name,table[ROOMS[name]][3])
        src = struct.unpack_from('>32H',data,start)
        # Locate the old palette by applying the T252 pass alone.
        _, old = adapt(name,table[ROOMS[name]][3],baseline=True)
        for (v,t),iso in discs.items():
            expected = old if t=='252b' else new
            assert tuple(expected) in read_line(iso,data,start), (v,t,name)
        groups = {}
        for j in range(line*16+1,line*16+16):
            groups.setdefault(old[j],{}).setdefault(src[j],j)
        for merged, members in groups.items():
            ids = sorted(members.values(),key=lambda j: src[j] in fixes)
            for j in ids[1:]:
                k = ids[0]
                assert new[k] != new[j]
                rows.append((name,line,k%16,j%16,src[k],src[j],merged,new[k],new[j],fixes[src[j]][1]))
    assert len(rows)==25
    with (out/'pairs253.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow('asset line indexA indexB sourceA sourceB T252 T253A T253B bankB'.split())
        for r in rows:
            writer.writerow([*r[:4],*(f'{c:03X}' for c in r[4:])])
    image = Image.new('RGB',(1010,1080),'#101924')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('consola.ttf',16)
    draw.text((18,15),'T253    /    25 pares de tons    /    Mega Drive USA',font=font,fill='#88f3ce')
    for x,s in [(18,'Recurso'),(327,'Linha / slots'),(475,'Base PCE'),(616,'T252'),(749,'T253'),(920,'ROM B')]:
        draw.text((x,52),s,font=font,fill='#e5edf5')
    for i,(name,line,a,b,x,y,c,u,v,bank) in enumerate(rows):
        top = 82+i*39
        if i%2==0:
            draw.rectangle((0,top-3,1010,top+34),fill='#1d2a39')
        for left,label in [(18,name),(327,f'{line}   {a:02} / {b:02}'),(920,f'${bank:04X}')]:
            draw.text((left,top+6),label,font=font,fill='#dce7f6')
        for left,pair in [(475,(x,y)),(616,(c,c)),(749,(u,v))]:
            for j,word in enumerate(pair):
                x0 = left+56*j
                fill = rgb(word)
                draw.rectangle((x0,top,x0+55,top+30),fill=fill)
                ink = 'black' if sum(a*b for a,b in zip(fill,(3,6,1)))>1270 else 'white'
                draw.text((x0+12,top+6),f'{word:03X}',font=font,fill=ink)
    image.save(out/'pairs253.png')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('cart',type=Path)
    audit(parser.parse_args().cart.read_bytes(),Path('build'))
