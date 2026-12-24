/* One independently loadable Word RAM module per PCE scene. */
#include <genesis.h>
#include "sgdk_terrain.h"

extern const u16 scene_tiles[], scene_map_words[], scene_palette[], scene_sat[];
extern const u16 scene_tile_count, scene_sat_words, scene_width, scene_height;
extern const u16 scene_format, scene_audio, scene_initial_x, scene_initial_y;
extern const u8 scene_next, scene_previous;
extern u8 next_module;
extern void cd_wait_frame(void);
extern u8 cd_read_buttons(void);
extern void cd_audio(u16 track);

/* H32 plane A/B, SAT and scroll table fit above the art in 64 KB VRAM. */
#define PLANE_A 0xC000
#define PLANE_B 0xE000
#define SAT 0xF000
#define HSCROLL 0xF400
#define BLANK_TILE (PLANE_A / TILE_SIZE - 1)
#define WIDTH 32
#define HEIGHT 28

static void display(u16 enable)
{
    *(vu16 *)VDP_CTRL_PORT = enable ? 0x8174 : 0x8134;
}

static void setup_vdp(void)
{
    static const u16 registers[] = {
        0x8004, 0x8200 | (PLANE_A >> 10), 0x833C, 0x8400 | (PLANE_B >> 13),
        0x8500 | (SAT >> 9), 0x8700, 0x8B00, 0x8C00, 0x8D00 | (HSCROLL >> 10),
        0x9000, 0x9100, 0x9200
    };
    static const u16 zeros[16] = {0};
    u16 blank_row[WIDTH];
    display(FALSE);
    for (u16 i = 0; i < sizeof(registers) / sizeof(*registers); i++)
        *(vu16 *)VDP_CTRL_PORT = registers[i];
    DMA_doCPUCopy(DMA_VRAM, (void *)zeros, BLANK_TILE * TILE_SIZE, 16, 2);
    DMA_doCPUCopy(DMA_VRAM, (void *)zeros, HSCROLL, 2, 2);
    DMA_doCPUCopy(DMA_VSRAM, (void *)zeros, 0, 2, 2);
    for (u16 x = 0; x < WIDTH; x++) blank_row[x] = BLANK_TILE;
    for (u16 y = 0; y < 32; y++)
        DMA_doCPUCopy(DMA_VRAM, blank_row, PLANE_B + y * WIDTH * 2, WIDTH, 2);
    DMA_doCPUCopy(DMA_VRAM, (void *)scene_tiles, 0, scene_tile_count * 16, 2);
    DMA_doCPUCopy(DMA_CRAM, (void *)scene_palette, 0, 64, 2);
    if (scene_sat_words)
        DMA_doCPUCopy(DMA_VRAM, (void *)scene_sat, SAT, scene_sat_words, 2);
    else
        DMA_doCPUCopy(DMA_VRAM, (void *)zeros, SAT, 4, 2);
}

static void draw_view(u16 left, u16 top)
{
    u16 row[WIDTH];
    for (u16 y = 0; y < HEIGHT; y++) {
        for (u16 x = 0; x < WIDTH; x++) {
            const u16 tx = left + x, ty = top + y;
            if (tx >= scene_width || ty >= scene_height)
                row[x] = BLANK_TILE;
            else if (scene_format)
                row[x] = sgdk_terrain_tile(scene_map_words, tx, ty);
            else
                row[x] = scene_map_words[(u32)ty * scene_width + tx];
        }
        DMA_doCPUCopy(DMA_VRAM, row, PLANE_A + y * WIDTH * 2, WIDTH, 2);
    }
}

#ifdef STAGE1A_PLAY
#include "stage1a_play.h"
#else
void main(void)
{
    u16 x = scene_initial_x, y = scene_initial_y;
    setup_vdp();
    draw_view(x, y);
    display(TRUE);
    cd_wait_frame();
    if (scene_audio) cd_audio(scene_audio);
    u8 previous = cd_read_buttons();
    for (;;) {
        cd_wait_frame();
        const u8 held = cd_read_buttons(), pressed = held & ~previous;
        previous = held;
        if (pressed & (BUTTON_A | BUTTON_C | BUTTON_START)) {
            next_module = (pressed & BUTTON_A) ? scene_previous : scene_next;
            if (scene_audio) cd_audio(0);
            display(FALSE);
            return;
        }
        const u16 old_x = x, old_y = y;
        if ((held & BUTTON_LEFT) && x) x--;
        if ((held & BUTTON_RIGHT) && x + WIDTH < scene_width) x++;
        if ((held & BUTTON_UP) && y) y--;
        if ((held & BUTTON_DOWN) && y + HEIGHT < scene_height) y++;
        if (x != old_x || y != old_y) draw_view(x, y);
    }
}
#endif
