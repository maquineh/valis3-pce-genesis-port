"""T255. Capture USA boss bank transitions in Genesis Plus GX 1.7.6.

Usage: python tools/capture_md_bosses.py "Valis III (USA)/Valis III (USA).md"
Only the starting room and entry coordinates in a temporary copy change.
"""
import csv
import ctypes as ct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np

import test_megacd_libretro as gx
from pack_md_backgrounds import rooms

# Room: slot, actor ID, first HP drop, normal and hit pointers at calls to $8CDC
CASES = {
    25: (2, 0x14, 1320, 0xb510, 0xb530),
    6: (1, 0x1f, 6063, 0xc628, 0xc648),
    26: (0, 0x2c, 1334, 0x226e, 0xe222),
    28: (0, 0x5c, 858, 0x6988, 0x12e08),
    29: (0, 0x51, 1438, 0x6716, 0x11168),
    24: (0, 0x67, 1030, 0x14fde, 0x14ffe),
}
OUT = Path('build/md255/combat')


def cram(snapshot):
    assert snapshot.startswith(b'GENPLUS-GX 1.7.6')
    raw = struct.unpack_from('<64H', snapshot, 0x22425)
    assert max(raw) <= 511 and not snapshot[0x22531] & 8
    return tuple((v & 7)*2 + (v & 56)*4 + (v & 448)*8 for v in raw)


def capture(path, room):
    rom = bytearray(path.read_bytes())
    descriptor = list(rooms(rom))[room][1]
    # Set $FFF414 before normal initialization, skip the intro at $57A.
    struct.pack_into('>5H', rom, 0x56a, 0x31fc, room, 0xf414, 0x601c, 0x4e71)
    if room in (24,29,28):
        struct.pack_into('>H',rom,descriptor+8,{24:6,29:8,28:12}[room])
    if room == 25:
        struct.pack_into('>H',rom,descriptor+4,224)
    if room == 26:
        struct.pack_into('>HHHH',rom,descriptor+4,176,80,3,1)

    slot, kind, n, normal, flash = CASES[room]
    d = OUT/str(room)
    d.mkdir(parents=True,exist_ok=True)
    clock = []
    trace = []
    core = None

    def keys(events, f, k):
        if k == 3:
            dialogue = len(clock)>11 and clock[-11] == clock[-1]
            return (f<340 and f%40<3) or (f>500 and f%45<3 and dialogue)
        if room==25 and f>1050:
            return {6:f%320<150, 7:f%320>=150, 0:f%32<3, 1:f%90<24}.get(k,False)
        return (k==7 and (f<1100 or f%400<200)) or (k==0 and f>820 and f%34<3)

    def before(engine, f):
        nonlocal core
        core = engine

    def after(f, video):
        if f<500:
            return
        ram = core.retro_get_memory_data(2)
        clock.append(ct.c_ubyte.from_address(ram+0xf4b3).value)
        if f<n-4:
            return
        actor = ram + 0xe15a + slot*206
        ident,hp = struct.unpack('<HH',ct.string_at(actor+12,4))
        hit = ct.c_uint16.from_address(actor+44).value
        assert ident == kind and ct.c_uint16.from_address(ram+0xf414).value == room
        size = core.retro_serialize_size()
        buf = ct.create_string_buffer(size)
        assert core.retro_serialize(buf,size)
        state = buf.raw
        bank = cram(state)[16:32]
        at = normal if bank == struct.unpack_from('>16H',rom,normal) else flash
        assert bank == struct.unpack_from('>16H',rom,at), (room,f,bank)
        w,h,pitch,fmt,raw = video
        assert fmt==2
        colors = np.count_nonzero(np.bincount(np.ndarray((h,w),'<u2',raw,strides=(pitch,2)).ravel()))
        assert colors<=61
        trace.append([f,ident,hp,hit,hex(at),colors,*[f'{v:03X}' for v in bank]])
        gx.write_png(d/f'{f}.png',video)
        (d/f'{f}.bin').write_bytes(state)

    with tempfile.TemporaryDirectory(dir=d) as tmp:
        cart = Path(tmp)/'start.md'
        cart.write_bytes(rom)
        sys.argv = ['gx','--core','build/stg1a-pal-runtime-20261204/genesis_plus_gx_libretro.dll',
                    '--system','build/stg1a-area4-full-20261205/ntsc-audit/system-clean-us',
                    '--cue',str(cart),'--output',str(d),'--frames',str(n+13),
                    '--script-only','--no-audio-file','--expect-video','ntsc']
        gx.event_pressed = keys
        gx.main(before_frame=before,after_frame=after)
    with (d/'combat.csv').open('w',newline='') as out:
        writer = csv.writer(out)
        writer.writerow('frame id hp hit bank colors'.split()+[f'index{i}' for i in range(16)])
        writer.writerows(trace)
    assert trace[3][2]>trace[4][2] and trace[4][3]==6
    assert [r[4] for r in trace].count(hex(flash))==6 and trace[-1][4]==hex(normal)


if __name__=='__main__':
    if len(sys.argv)==3:
        capture(Path(sys.argv[1]),int(sys.argv[2]))
    else:
        def run(i):
            subprocess.run([sys.executable,__file__,sys.argv[1],str(i)],check=True)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(run,CASES))
