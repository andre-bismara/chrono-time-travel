package com.andrebismara.ecosdotempo;

import android.graphics.Bitmap;

final class Emulator {
    static {
        System.loadLibrary("retro");
        System.loadLibrary("ecos");
    }
    static native int load(byte[] rom);
    static native int run(int buttons, Bitmap frame, short[] audio);

    // bits do controle, na numeração do libretro
    static final int START = 1 << 3, UP = 1 << 4, DOWN = 1 << 5,
            LEFT = 1 << 6, RIGHT = 1 << 7, A = 1 << 8;
}
