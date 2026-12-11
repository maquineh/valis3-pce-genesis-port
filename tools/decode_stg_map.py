"""Try to align the STG map word region with the captured Stage 2 BAT.

The logical MODE1 payload is deinterleaved before analysis. Raw tile patterns
begin at +0x6000 and use direct PCE indices from $100. This scans the
0x27C8..0x6000 candidate word region against the captured BAT; a match would
support a map hypothesis, but no exact BAT window is assumed.
"""
import sys
sys.path.insert(0, 'tools')
import numpy as np
from cd_data import read_mode1_user_sectors
from pce_state import decompress, parse

STATE = 'Valis III (Japan).dad575d3e6e26b145cc260e5858b8c48.mc0'
v = parse(decompress(STATE))
vram = v['VRAM'][2]
w = np.frombuffer(vram, dtype='<u2')
d = open('build/extracted/data/track_02.bin', 'rb').read()
blk = read_mode1_user_sectors(d, 344, 40)
TILES = 0x6000


def block_tile_off(t):
    if not 0x100 <= t < 0x800:
        return None
    off = TILES + (t - 0x100) * 32
    return off if off + 32 <= len(blk) else None


# The STG tile bank is indexed directly at PCE tile $100.
b2v = {}
for t in range(0x100, 0x800):
    off = block_tile_off(t)
    if off is not None and blk[off:off + 32] == vram[t * 32:(t + 1) * 32]:
        b2v[t] = t
print('b2v mapped', len(b2v), 'of', 0x700)

# convert the map region to VRAM-order words
region = blk[0x27C8:TILES]
rw = np.frombuffer(region, dtype='<u2')
conv = np.full(len(rw), 0xFFFF, dtype=np.uint16)
for i, x in enumerate(rw):
    t = x & 0xFFF
    if t in b2v:
        conv[i] = ((x >> 12) << 12) | b2v[t]
print('converted', int((conv != 0xFFFF).sum()), 'of', len(conv))

# longest common run between conv and BAT bottom half (row-major 64)
bat = w[2048:4096]
# search conv for long runs of bat
best = (0, 0, 0)
for off in range(0, len(bat) - 8):
    # find how many consecutive words of bat[off:] appear in conv
    pat = bat[off:off + 8]
    hits = np.where(np.lib.stride_tricks.sliding_window_view(conv, 8) == pat)[0]
    if len(hits):
        for h in hits[:1]:
            ln = 0
            while off + ln < len(bat) and h + ln < len(conv) and bat[off + ln] == conv[h + ln]:
                ln += 1
            if ln > best[0]:
                best = (ln, off, int(h))
print('best run: %d words  bat_off=%d conv_off=%05X' %
      (best[0], best[1], (best[2] * 2 + 0x27C8) if best[0] else 0))
# also direct 16-bit equality count in the first 2048 words for a few offsets
for start in (0, 0x400, 0x800, 0xC00, 0x1000, 0x2000):
    seg = conv[start:start + 2048]
    if len(seg) == 2048:
        eq = int((seg == bat).sum())
        print('conv[%05X:+2048] == bat words: %d/2048' % (start * 2 + 0x27C8, eq))
