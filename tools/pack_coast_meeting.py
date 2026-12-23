"""PCE coast guard and English text for the coast opening."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pack_stage_state import OUT, packed, pack_sprite

PAGES = (
    ("SOLDIER", "Ramses and his army are", "taking the Dream World."),
    ("SOLDIER", "Vanity Castle has fallen", "to his troops."),
    ("SOLDIER", "And Princess Valna...", "They've taken her prisoner!"),
    ("YUKO", "What will become of", "the Dream World?"),
    ("SOLDIER", "They say Princess Valna", "is held in Garu Tower,", "above the waterfall."),
    ("SOLDIER", "I tried to save her. Winged", "demons above the falls", "drove me back. I'm sorry."),
)


def guard():
    # PCE coast SAT at frame 3900, coordinates (276,184) and (308,200).
    from pack_stage_state import ROOT, STEM, load, component_pixels
    vram = load(ROOT/(STEM+'.mc0'))['VRAM']
    pixels = component_pixels(vram, [(0,8,584,0x1180),(32,24,558,0x80)],48,40)
    return pack_sprite(pixels)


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
    art = guard() + b''.join(tiles)
    assert 633 + len(art)//32 <= 960
    (OUT/'coast_meeting.bin').write_bytes(maps+art)
    print(len(art)//32, 'tiles')


if __name__ == '__main__':
    generate()
