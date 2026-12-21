"""Build authored two-screen routes from the local PCE terrain sheets."""
from pathlib import Path
from struct import pack
from cd_data import read_mode1_user_sectors
from pce_gfx import bg_tile_pixels

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/res/gfx"
# room, sector, backdrop row, floor row, two raised shelves (tile x,y), tint
ROOMS = [
    ("3b", 504, 8, 0, ((11, 18), (38, 16)), (4, 6, 7)),
    ("4b", 584, 14, 2, ((16, 16), (43, 18)), (7, 4, 5)),
    ("4c", 624, 0, 16, ((12, 17), (36, 15)), (5, 4, 7)),
    ("5a", 664, 16, 0, ((18, 15), (42, 17)), (7, 3, 2)),
]


def build(track, room, sector, sky, floor, shelves, tint):
    block = read_mode1_user_sectors(track, sector, 40)
    assert block[:5] == ("STG" + room.upper()).encode()
    tiles = [bytes(32)]
    def cell(x, y):
        start = 0x6000 + (y * 16 + x) * 32
        pixels = bg_tile_pixels(block[start:start + 32])
        tile = bytes(row[k] * 16 + row[k+1] for row in pixels for k in range(0, 8, 2))
        if tile not in tiles:
            tiles.append(tile)
        return tiles.index(tile)

    tiles.append(bytes.fromhex("ffffffff bbbbbbbb 44444444 45665443 34554332 22222222 11111111 00000000"))
    front, back = [0]*2048, [0]*2048
    for x in range(64):
        for y in range(28):
            if y >= 22:
                front[y*64+x] = 0x2000 | (1 if y == 22 else cell(x % 6, floor + (y-22) % 3))
            else:
                # Mirror at landscape edges and keep a single horizon.
                u = x % 32
                flip = 0x800 if u >= 16 else 0
                col = min(u, 31-u)
                if room == "3b":
                    if 6 <= y < 14 and x < 32:
                        back[y*64+x] = cell(15-col, sky+y-6) | (flip ^ 0x800)
                    elif y >= 14:
                        back[y*64+x] = cell(8+col%8, 18+(y-14)%6) | flip
                elif room == "4b":
                    back[y*64+x] = cell(col, sky + min(7,abs(y-12))) | flip | (0x1000 if y<12 else 0)
                elif room == "4c":
                    if y < 8 or y >= 14:
                        back[y*64+x] = cell(col, sky + (y if y<8 else 21-y)) | flip | (0x1000 if y>=14 else 0)
                elif y>=14:
                    back[y*64+x] = cell(col, sky+y-14) | flip
                elif x%12<3:
                    back[y*64+x] = cell(x%12, 3+y%3)
        for left, top in shelves:
            if left <= x < left + 9:
                front[top*64+x] = 0x2000 | 1
    assert len(tiles) <= 176, (room,len(tiles))
    def ramp(boost):
        return b"".join(pack(">H", sum(round(min(7, (c+boost)*i/15)) << shift
                                      for c, shift in zip(tint, (1,5,9)))) for i in range(16))
    actors = (OUT / "stage3a_state_actor_pal.bin").read_bytes()[64:]
    if room.startswith("4"):
        actors = (OUT / "stage4a_hw2_pal.bin").read_bytes()[64:96] + actors[32:]
    if room == "5a":
        actors = bytes(b for pair in zip(actors[1:32:2],actors[:32:2]) for b in (pair[0]>>4, ((pair[0]&15)<<4)|pair[1])) + actors[32:]
    data = b"".join(tiles).ljust(176*32, bytes(1))
    data += bytes([0,63]) + ramp(-2) + ramp(2) + actors
    data += pack(">4096H", *front, *back)
    assert len(data) == 13954
    (OUT / ("late" + room + ".bin")).write_bytes(data)
    surfaces = ", ".join("{%d,%d,%d,%d}" % (x*8,x*8+71,y*8,y*8) for x,y in shelves)
    return "#define SHELVES_" + room.upper() + " " + surfaces


if __name__ == "__main__":
    track = (ROOT / "build/extracted/data/track_02.bin").read_bytes()
    lines = [build(track, *room) for room in ROOMS]
    (ROOT / "game/src/late_shelves.h").write_text("\n".join(lines) + "\n")
