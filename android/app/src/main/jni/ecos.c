/* Ponte mínima entre o app Android e o núcleo libretro do Snes9x (libretro.so). */
#include <android/bitmap.h>
#include <dlfcn.h>
#include <jni.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct game_info { const char *path; const void *data; size_t size; const char *meta; };
struct system_info { const char *name, *version, *extensions; bool need_fullpath, block_extract; };
struct av_info {
    struct { unsigned base_width, base_height, max_width, max_height; float aspect; } geometry;
    struct { double fps, sample_rate; } timing;
};

static void (*core_run)(void);
static unsigned buttons;
static AndroidBitmapInfo target;
static uint8_t *pixels;
static int16_t samples[8192];
static size_t sample_count;

/* Core settings: accept only RGB565 and duplicate frames. */
static bool environment(unsigned cmd, void *data) {
    if (cmd == 10) return *(const int *)data == 2;          /* só RGB565 */
    if (cmd == 3) { *(bool *)data = true; return true; }    /* aceita quadro repetido */
    return false;
}
/* Copy a frame into the Android bitmap. */
static void video(const void *data, unsigned width, unsigned height, size_t pitch) {
    if (!data || !pixels) return;
    unsigned w = width < target.width ? width : target.width;
    unsigned h = height < target.height ? height : target.height;
    for (unsigned y = 0; y < h; y++)
        memcpy(pixels + y * target.stride, (const uint8_t *)data + y * pitch, w * 2);
}
/* Collect audio samples. */
static size_t audio_batch(const int16_t *data, size_t frames) {
    size_t room = (sizeof samples / sizeof samples[0] - sample_count) / 2;
    size_t n = frames < room ? frames : room;
    memcpy(samples + sample_count, data, n * 4);
    sample_count += n * 2;
    return frames;
}
/* Single-sample audio callback. */
static void audio_sample(int16_t l, int16_t r) { int16_t s[2] = { l, r }; audio_batch(s, 1); }
/* Input is set before each frame. */
static void input_poll(void) {}
/* Report held buttons to the core. */
static int16_t input_state(unsigned port, unsigned device, unsigned index, unsigned id) {
    return port == 0 && device == 1 && id < 16 ? (buttons >> id) & 1 : 0;
}

/* devolve a taxa de áudio, ou 0 se algo falhar */
/* Emulator.load: open the core, register callbacks and load the ROM. */
JNIEXPORT jint JNICALL
Java_com_andrebismara_ecosdotempo_Emulator_load(JNIEnv *env, jclass cls, jbyteArray rom) {
    void *core = dlopen("libretro.so", RTLD_NOW);
    if (!core) return 0;
#define SYM(type, name, ...) type (*name)(__VA_ARGS__) = (type (*)(__VA_ARGS__))dlsym(core, #name); if (!name) return 0
#define SET(name, fn) do { SYM(void, name, void *); name((void *)fn); } while (0)
    SET(retro_set_environment, environment);
    SYM(void, retro_init, void);
    retro_init();
    SET(retro_set_video_refresh, video);
    SET(retro_set_audio_sample, audio_sample);
    SET(retro_set_audio_sample_batch, audio_batch);
    SET(retro_set_input_poll, input_poll);
    SET(retro_set_input_state, input_state);
    SYM(bool, retro_load_game, const struct game_info *);
    SYM(void, retro_get_system_av_info, struct av_info *);
    SYM(void, retro_run, void);

    jsize size = (*env)->GetArrayLength(env, rom);
    void *copy = malloc(size);                 /* fica na memória enquanto o jogo roda */
    if (!copy) return 0;
    (*env)->GetByteArrayRegion(env, rom, 0, size, copy);
    struct game_info game = { "ecos-do-tempo.sfc", copy, (size_t)size, NULL };
    if (!retro_load_game(&game)) return 0;
    struct av_info av;
    retro_get_system_av_info(&av);
    core_run = retro_run;
    return (jint)(av.timing.sample_rate + 0.5);
}

/* roda um quadro; devolve quantos valores de áudio foram escritos */
/* Emulator.run: run one frame into the bitmap and audio array. */
JNIEXPORT jint JNICALL
Java_com_andrebismara_ecosdotempo_Emulator_run(JNIEnv *env, jclass cls, jint pad, jobject bitmap, jshortArray audio) {
    void *locked = NULL;
    if (AndroidBitmap_getInfo(env, bitmap, &target) || AndroidBitmap_lockPixels(env, bitmap, &locked)) return 0;
    pixels = locked;
    buttons = (unsigned)pad;
    sample_count = 0;
    core_run();
    pixels = NULL;
    AndroidBitmap_unlockPixels(env, bitmap);
    jsize max = (*env)->GetArrayLength(env, audio);
    jsize n = (jsize)sample_count < max ? (jsize)sample_count : max;
    (*env)->SetShortArrayRegion(env, audio, 0, n, samples);
    return n;
}
