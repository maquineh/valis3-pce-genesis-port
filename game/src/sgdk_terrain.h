#ifndef VALIS_SGDK_TERRAIN_H
#define VALIS_SGDK_TERRAIN_H

/* The scene compiler writes 256 page indices, then 256 metatiles (four
 * big-endian VDP words each), then a 256-byte cell grid per occupied page.
 * Page zero is empty. x and y are 8-pixel tile coordinates in the world. */
static inline unsigned short sgdk_terrain_tile(const unsigned short *map,
                                              unsigned short x, unsigned short y)
{
    const unsigned char *grid = (const unsigned char *)map;
    unsigned short page = grid[(y >> 5) * 16 + (x >> 5)];
    if (!page) return 0;
    const unsigned char *cells = grid + 256 + 2048 + (page - 1) * 256;
    unsigned short cell = cells[((y >> 1) & 15) * 16 + ((x >> 1) & 15)];
    return map[128 + cell * 4 + (y & 1) * 2 + (x & 1)];
}

#endif
