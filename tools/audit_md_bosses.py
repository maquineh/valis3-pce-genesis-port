"""Compare GX save-state CRAM and combat frames. Run from the checkout after
capture_md_bosses.py and the two port capture suites in the T255 checkpoint.
"""
import csv
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from capture_md_bosses import CASES, OUT, cram
from pack_md_backgrounds import GFX, rooms
from audit_md_shades import BASE, rgb

NAMES = {25:'Telhado', 29:'Ashura', 24:'Glames', 6:'Lago', 26:'Muralha',
         28:'Zalude', 'keep':'Fortaleza', 'trial':'Prova'}
SHARED = {25:'roof', 29:'ashura', 24:'glames'}
BUILD = Path('build')
INK = '#dce6f5'
MINT = '#77edcf'
GOLD = '#ffd08b'
FONT = ImageFont.truetype('consola.ttf',15)
BOLD = ImageFont.truetype('consolab.ttf',20)


def records(path):
    with path.open() as f:
        return {int(r['frame']):r for r in csv.DictReader(f)}


def shot(key, region, rev, delay=0):
    if rev=='MD':
        d = OUT/str(key)
        return d, CASES[key][2], 1, '', '', records(d/'combat.csv')
    if key in (25,'keep'):
        folder = ('t' if key==25 else 'keep')+rev+'-'+region
        d = BUILD/'roof255'/(folder+(f'-delay{delay}' if delay else ''))
        rows = records(d/'audit.csv')
        n = next(i for i in rows if i-1 in rows and int(rows[i]['hp'])<int(rows[i-1]['hp']))
        return d,n,1,'','',rows
    d = BUILD/'port255'/f't{rev}-{region}'/SHARED.get(key,key)
    return d,int((d/'first.txt').read_text()),2,'state_','frame_',records(d/'combat.csv')


def measure(writer, key, region, rev, rom, delay=0):
    d,n,line,state,img,rows = shot(key,region,rev,delay)
    length = 5 if region=='PAL' else 6
    assert int(rows[n]['hp'])<int(rows[n-1]['hp'])
    frames = {}
    for delta in range(-3,15 if key==25 and rev!="MD" else 13):
        f = n+delta
        b = (d/f'{state}{f}.bin').read_bytes()
        palette = cram(b)[16*line:16*line+16]
        path = d/f'{img}{f}.png'
        with Image.open(path) as pic:
            colors = len(pic.convert('RGB').getcolors(65536))
        assert colors<=61 and colors==int(rows[f]['colors'])
        frames[delta] = (path, palette, f, colors)
        if delta==-3:
            initial = palette
        if rev=='MD' or (rev=='255' and key in SHARED):
            src = CASES[key][4 if 2<=delta<2+length else 3]
            target = struct.unpack_from('>15H',rom,src+2)
            assert palette[1:]==target and palette[0]==(struct.unpack_from('>H',rom,src)[0] if rev=='MD' else initial[0]), (key,region,rev,delta)
        elif key in ('trial','keep'):
            assert palette==initial
        writer.writerow([key,region,rev,delay,f,delta,rows[f]['hp'],colors,line,
                         *[f'{c:03X}' for c in palette]])
    assert frames[max(frames)][1]==initial
    return frames


def heading(im,title,subtitle):
    draw = ImageDraw.Draw(im)
    draw.text((24,16),title,font=BOLD,fill=MINT)
    draw.text((24,46),subtitle,font=FONT,fill=INK)
    for j,text in enumerate(('ANTES DO GOLPE','DANO','RECUPERAÇÃO')):
        draw.text((165+340*j,79),text,font=FONT,fill=GOLD if j==1 else MINT)


def render(im, y, label, desc, frames, impact, recovery):
    draw = ImageDraw.Draw(im)
    draw.rectangle((12,y,1170,y+294),fill='#142236')
    draw.text((22,y+12),label,font=BOLD,fill=INK)
    draw.multiline_text((22,y+49),desc,font=FONT,fill=MINT,spacing=7)
    for j,delta in enumerate((-1,impact,recovery)):
        path,pal,f,count = frames[delta]
        x = 165+j*340
        with Image.open(path) as pic:
            im.paste(pic,(x+(320-pic.width)//2,y+8))
        draw.text((x+10,y+239),f'Quadro {f}   /   {count} cores na tela',font=FONT,fill=INK)
        for i,c in enumerate(pal[1:]):
            left=x+10+i*20
            draw.rectangle((left,y+264,left+18,y+282),fill=rgb(c))


def canvas(rows):
    return Image.new('RGB',(1184,116+rows*302),'#091423')


def main(rom):
    list(rooms(rom))
    with (BUILD/'boss255.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow('room region build delay frame delta hp colors line'.split()+
                        [f'index{i}' for i in range(16)])
        refs = canvas(6)
        heading(refs,'T255   /   Mega Drive USA     •     6 chefes em combate',
                'CRAM 1, índices 1 a 15 em ordem. Os endereços indicam os bancos normal e de dano no cartucho.')
        md = {}
        for j,key in enumerate(NAMES):
            if key not in CASES:
                continue
            md[key] = measure(writer,key,'NTSC','MD',rom)
            _,_,_,normal,damage = CASES[key]
            render(refs,108+j*302,NAMES[key],f'Sala {key:02}\n\n${normal:X}\n${damage:X}',md[key],3,9)
        refs.save(BUILD/'boss255-MD.png')
        for region in ('NTSC','PAL'):
            im = canvas(9)
            heading(im,f'T255   /   Chefes em comum     •     Mega CD {region}',
                    'CRAM 1 no telhado e no cartucho, CRAM 2 nos outros duelos do port. Poses e cenários podem variar.')
            other = canvas(4)
            heading(other,f'T255   /   Encontros preservados     •     Mega CD {region}',
                    'Sem troca de paleta no impacto. A fortaleza e a prova ocultam o sprite durante parte do dano.')
            for j,key in enumerate(SHARED):
                y = 108+906*j
                render(im,y,NAMES[key],'MD USA\nSala '+str(key),md[key],3,9)
                for k,rev in enumerate(('254','255')):
                    a = measure(writer,key,region,rev,rom)
                    render(im,y+302*(k+1),NAMES[key],f'T{rev}\n{region}',a,2,14 if key==25 else 11)
            for j,key in enumerate(('keep','trial')):
                for k,rev in enumerate(('254','255')):
                    a = measure(writer,key,region,rev,rom)
                    render(other,108+(2*j+k)*302,NAMES[key],f'T{rev}\n{region}',a,1,12)
                    if k:
                        assert all(a[t][1]==old[t][1] for t in a)
                        assert all(a[t][0].read_bytes()==old[t][0].read_bytes() for t in a)
                    old = a
            im.save(BUILD/f'boss255-{region}.png')
            other.save(BUILD/f'preserved255-{region}.png')
            for name in ('phase4a0','phase4a1','phase4b0','phase4b1','phase4b2',
                         'stage2_state_pal','stage2a2_state_pal','stage2_boss_pal'):
                data = (GFX/(name+'.bin')).read_bytes()
                for rev in ('254','255'):
                    assert data in (BASE/f't{rev}-{region}/valis3.iso').read_bytes(),name
        for delay in range(1,6):
            measure(writer,25,'PAL','255',rom,delay)


if __name__=='__main__':
    main(Path(sys.argv[1]).read_bytes())


