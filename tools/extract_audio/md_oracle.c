/* Headless libretro runner. Link with the PCE core for the source or the
 * Genesis Plus GX core for the target. See docs/av-oracle.md. */
#include <libretro.h>
#include <errno.h>
#include <limits.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *bios_dir, *ppm_path;
static const char *trace_dir;
static FILE *wav;
static unsigned frame, first, last, mask;
static uint32_t samples;
static int saved_video, failed;
static enum retro_pixel_format pixel_format = RETRO_PIXEL_FORMAT_0RGB1555;

static void core_log(enum retro_log_level level, const char *format, ...)
{
    (void)level;
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
}

static bool environment(unsigned cmd, void *data)
{
    switch (cmd) {
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
        ((struct retro_log_callback *)data)->log = core_log;
        return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
        *(const char **)data = bios_dir;
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        /* Request complete video buffers, including the selected last frame. */
        *(bool *)data = false;
        return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: {
        enum retro_pixel_format requested = *(enum retro_pixel_format *)data;
        if (requested != RETRO_PIXEL_FORMAT_XRGB8888 &&
            requested != RETRO_PIXEL_FORMAT_RGB565 &&
            requested != RETRO_PIXEL_FORMAT_0RGB1555)
            return false;
        pixel_format = requested;
        return true;
    }
    case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS:
        return true;
    default:
        return false;
    }
}

static void write_le(FILE *out, uint32_t value, unsigned bytes)
{
    while (bytes--) {
        if (fputc(value & 255, out) == EOF) failed = 1;
        value >>= 8;
    }
}

static void wav_header(unsigned rate)
{
    uint32_t bytes = samples * 4;
    rewind(wav);
    fwrite("RIFF", 1, 4, wav);
    write_le(wav, 36 + bytes, 4);
    fwrite("WAVEfmt ", 1, 8, wav);
    write_le(wav, 16, 4);
    write_le(wav, 1, 2);
    write_le(wav, 2, 2);
    write_le(wav, rate, 4);
    write_le(wav, rate * 4, 4);
    write_le(wav, 4, 2);
    write_le(wav, 16, 2);
    fwrite("data", 1, 4, wav);
    write_le(wav, bytes, 4);
}

static size_t audio_batch(const int16_t *pcm, size_t count)
{
    if (frame >= first) {
        if (count > (UINT32_MAX - 36) / 4 - samples) {
            failed = 1;
            return 0;
        }
        for (size_t i = 0; i < count * 2; ++i)
            write_le(wav, (uint16_t)pcm[i], 2);
        samples += (uint32_t)count;
    }
    return count;
}

static void audio_sample(int16_t left, int16_t right)
{
    int16_t pair[2] = {left, right};
    audio_batch(pair, 1);
}

static void video(const void *pixels, unsigned width, unsigned height, size_t pitch)
{
    if (!pixels || (frame != last && (!trace_dir || frame % 60))) return;
    const char *path = ppm_path;
    char checkpoint[2048];
    if (frame != last) {
        if (snprintf(checkpoint, sizeof(checkpoint), "%s/%06u.ppm", trace_dir, frame)
            >= (int)sizeof(checkpoint)) { failed = 1; return; }
        path = checkpoint;
    }
    FILE *out = fopen(path, "wb");
    if (!out) { failed = 1; return; }
    fprintf(out, "P6\n%u %u\n255\n", width, height);
    for (unsigned y = 0; y < height; ++y) {
        const uint8_t *row = (const uint8_t *)pixels + y * pitch;
        for (unsigned x = 0; x < width; ++x) {
            uint8_t rgb[3];
            if (pixel_format == RETRO_PIXEL_FORMAT_XRGB8888) {
                uint32_t p;
                memcpy(&p, row + 4 * x, sizeof(p));
                rgb[0] = p >> 16; rgb[1] = p >> 8; rgb[2] = p;
            } else {
                uint16_t p;
                unsigned green_bits = pixel_format == RETRO_PIXEL_FORMAT_RGB565 ? 6 : 5;
                memcpy(&p, row + 2 * x, sizeof(p));
                unsigned green_max = (1u << green_bits) - 1;
                rgb[0] = ((p >> (green_bits + 5)) & 31) * 255 / 31;
                rgb[1] = ((p >> 5) & green_max) * 255 / green_max;
                rgb[2] = (p & 31) * 255 / 31;
            }
            if (fwrite(rgb, 1, 3, out) != 3) failed = 1;
        }
    }
    if (fclose(out)) failed = 1;
    if (frame == last) saved_video = 1;
}

static void write_checkpoint(const char *extension, const void *bytes, size_t length)
{
    char path[2048];
    if (!bytes || !length || snprintf(path, sizeof(path), "%s/%06u.%s",
        trace_dir, frame, extension) >= (int)sizeof(path)) { failed = 1; return; }
    FILE *out = fopen(path, "wb");
    if (!out) { perror(path); failed = 1; return; }
    if (fwrite(bytes, 1, length, out) != length) failed = 1;
    if (fclose(out)) failed = 1;
}

static void poll_input(void) {}

static int16_t input(unsigned port, unsigned device, unsigned index, unsigned id)
{
    if (port || index || device != RETRO_DEVICE_JOYPAD) return 0;
    if (id == RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)mask;
    return id < 16 && ((mask >> id) & 1);
}

static unsigned number(const char *s)
{
    char *end;
    errno = 0;
    unsigned long n = strtoul(s, &end, 10);
    if (errno || *s < '0' || *s > '9' || *end || n >= UINT_MAX) {
        fprintf(stderr, "Invalid frame number: %s\n", s);
        exit(2);
    }
    return (unsigned)n;
}

/* Each line changes the held mask on a 0-based frame. */
static int next_input(FILE *script, unsigned *when, unsigned *buttons)
{
    int n = fscanf(script, "%u %x", when, buttons);
    if (n == EOF && !ferror(script)) return 0;
    if (n != 2 || *buttons > UINT16_MAX) {
        fprintf(stderr, "Invalid joypad script\n");
        exit(2);
    }
    return 1;
}

int main(int argc, char **argv)
{
    if (argc < 7 || argc > 9) {
        fprintf(stderr, "Usage: %s CUE BIOS_DIR FIRST_FRAME LAST_FRAME OUT.wav OUT.ppm [INPUT.txt [TRACE_DIR]]\n", argv[0]);
        return 2;
    }
    bios_dir = argv[2];
    first = number(argv[3]);
    last = number(argv[4]);
    ppm_path = argv[6];
    if (first > last || !strcmp(argv[5], ppm_path)) return 2;
    trace_dir = argc == 9 ? argv[8] : NULL;
    FILE *script = argc >= 8 ? fopen(argv[7], "r") : NULL;
    if (argc >= 8 && !script) { perror(argv[7]); return 2; }
    unsigned when = 0, buttons = 0;
    int pending = script && next_input(script, &when, &buttons);
    struct retro_system_info system = {0};
    struct retro_system_av_info av = {0};
    struct retro_game_info game = {0};
    game.path = argv[1];
    retro_set_environment(environment);
    retro_set_video_refresh(video);
    retro_set_audio_sample(audio_sample);
    retro_set_audio_sample_batch(audio_batch);
    retro_set_input_poll(poll_input);
    retro_set_input_state(input);
    retro_init();
    retro_get_system_info(&system);
    if (!retro_load_game(&game)) {
        fprintf(stderr, "Core could not open %s\n", game.path);
        retro_deinit();
        return 1;
    }
    retro_get_system_av_info(&av);
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    wav = fopen(argv[5], "wb");
    if (!wav) { perror(argv[5]); return 1; }
    unsigned rate = (unsigned)(av.timing.sample_rate + 0.5);
    wav_header(rate);
    for (frame = 0; frame <= last && !failed; ++frame) {
        if (pending && when == frame) {
            mask = buttons;
            pending = next_input(script, &when, &buttons);
            if (pending && when <= frame) {
                fprintf(stderr, "Input frames must increase\n");
                failed = 1;
                break;
            }
        }
        retro_run();
        if (trace_dir && frame % 60 == 0)
            write_checkpoint("ram", retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM),
                             retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM));
        if (trace_dir && frame == first) {
            size_t length = retro_serialize_size();
            void *state = malloc(length);
            if (!state || !retro_serialize(state, length)) failed = 1;
            else write_checkpoint("state", state, length);
            free(state);
        }
    }
    wav_header(rate);
    if (ferror(wav) || fclose(wav)) failed = 1;
    if (script) fclose(script);
    retro_unload_game();
    retro_deinit();
    fprintf(stderr, "%s %s | frames %u..%u | %.8g fps | %u stereo samples at %u Hz\n",
            system.library_name, system.library_version, first, last, av.timing.fps, samples, rate);
    return failed || !samples || !saved_video;
}
