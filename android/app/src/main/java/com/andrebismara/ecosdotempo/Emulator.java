package com.andrebismara.ecosdotempo;

import android.graphics.Bitmap;

/** Java side of the native bridge to the emulator core. */
final class Emulator {
    static {
        System.loadLibrary("retro");
        System.loadLibrary("ecos");
    }
    /** Load the ROM; returns the audio sample rate or 0. */
    static native int load(byte[] rom);
    /** Run one frame; returns the number of audio samples. */
    static native int run(int buttons, Bitmap frame, short[] audio);

    // bits do controle, na numeração do libretro
    static final int START = 1 << 3, UP = 1 << 4, DOWN = 1 << 5,
            LEFT = 1 << 6, RIGHT = 1 << 7, A = 1 << 8;
}
