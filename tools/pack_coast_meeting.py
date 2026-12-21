"""Original kneeling guard poses and English text for the coast opening."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pack_stage_state import OUT, packed, pack_sprite

PAGES = (
    ("SOLDIER", "Ramses and his army are", "taking the Dream World."),
    ("SOLDIER", "Vanity Castle has fallen", "to his troops."),
    ("SOLDIER", "And Princess Valna...", "They've taken her prisoner!"),
    ("YUKO", "What will become of", "the Dream World?"),
)


def guard(dy):
    # One hand and both legs stay planted while the chest rises and sinks.
    im = Image.new('L', (48, 40))
    d = ImageDraw.Draw(im)
    def shape(coords, color):
        d.polygon(coords, color, 14)
    shape([(21,29),(29,30),(33,36),(38,36),(39,33),(42,34),(41,39),(29,39)],2)
    d.line([(29,35),(31,37),(37,37)],4)
    shape([(24,23),(30,28),(25,35),(19,38),(12,38),(15,35),(20,31)],1)
    d.line([(20,34),(24,30),(26,30)],3,2)
    shape([(20,25),(25,25),(30,31),(26,34),(18,30)],7)
    d.line((23,29,28,32),8,2)
    y = 14 + dy
    shape([(11,y+3),(18,y),(25,y+2),(30,26),(25,29),(18,25),(13,y+9)],2)
    d.line([(17,y+2),(22,y+4),(24,24)],4,2)
    shape([(13,y+5),(17,y+8),(12,30),(6,38),(3,36),(8,27)],3)
    d.line([(11,y+8),(9,28),(5,34)],4)
    d.line((5,33,8,35),8,2)
    shape([(4,36),(7,37),(6,39),(0,39),(1,38)],6)
    shape([(10,y+2),(17,y+3),(14,y+10),(10,y+9),(8,y+6)],5)
    d.point((10,y+6),14)
    d.line((11,y+9,14,y+9),12)
    shape([(7,y+4),(9,y),(15,y-2),(20,y+1),(19,y+7),(15,y+5),(14,y+3)],3)
    d.line([(9,y+2),(12,y),(15,y)],4)
    d.line([(9,y+4),(14,y+2),(16,y+4)],8)
    shape([(21,y+4),(24,y+1),(29,y+5),(32,26),(21,32),(18,29),(26,25)],3)
    d.line([(24,y+3),(28,y+6),(29,24)],4)
    d.line((23,27,25,29),8,2)
    d.line((21,29,18,27),6,2)
    d.line((18,26,19,28),13)
    return pack_sprite(np.asarray(im).tolist())


def generate():
    tiles = {}
    maps = bytearray()
    font = ImageFont.load_default(size=12)
    for page in PAGES:
        box = Image.new('L', (240,80),14)
        draw = ImageDraw.Draw(box)
        for i,c in enumerate((14,2,9,15,9,2,1)):
            draw.rectangle((i,i,239-i,79-i),outline=c)
        for line, text in enumerate(page):
            assert len(text) <= 28
            for col, ch in enumerate(text):
                glyph = Image.new('L',(8,16))
                ImageDraw.Draw(glyph).text((0,1), ch, font=font, fill=255)
                mask = glyph.point(lambda x: 255 if x >= 90 else 0)
                box.paste(8 if line == 0 else 15,(10+8*col,7+16*line,18+8*col,23+16*line),mask)
        for y in range(0,80,8):
            for x in range(0,240,8):
                t = packed(np.asarray(box)[y:y+8,x:x+8].ravel().tolist())
                maps.extend(tiles.setdefault(t,len(tiles)).to_bytes(2,'big'))
    art = b''.join(guard(i) for i in (0,1,3)) + b''.join(tiles)
    assert 645 + len(art)//32 <= 960
    (OUT/'coast_meeting.bin').write_bytes(maps+art)
    print(len(art)//32, 'tiles')


if __name__ == '__main__':
    generate()
