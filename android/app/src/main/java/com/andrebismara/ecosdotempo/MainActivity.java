package com.andrebismara.ecosdotempo;

import android.app.Activity;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.widget.Toast;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;

/** App entry point: loads the game and forwards input. */
public final class MainActivity extends Activity {
    private static int sampleRate; // o jogo é carregado uma única vez por processo
    private GameView view;

    /** Load the ROM once and show the game view. */
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        if (sampleRate == 0) sampleRate = Emulator.load(readRom());
        if (sampleRate == 0) {
            Toast.makeText(this, "Não foi possível abrir o jogo.", Toast.LENGTH_LONG).show();
            finish();
            return;
        }
        view = new GameView(this, sampleRate);
        setContentView(view);
    }

    /** Read the bundled ROM from the assets. */
    private byte[] readRom() {
        try (InputStream in = getAssets().open("ecos-do-tempo.sfc")) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buffer = new byte[16384];
            for (int n; (n = in.read(buffer)) > 0; ) out.write(buffer, 0, n);
            return out.toByteArray();
        } catch (IOException e) {
            return new byte[0];
        }
    }

    /** Go full screen, or release buttons when focus is lost. */
    @Override
    @SuppressWarnings("deprecation")
    public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        } else if (view != null) {
            view.releaseAll();
        }
    }

    // teclado e controle físico
    /** Map a key code to an emulator button. */
    private static int bit(int code) {
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_UP: return Emulator.UP;
            case KeyEvent.KEYCODE_DPAD_DOWN: return Emulator.DOWN;
            case KeyEvent.KEYCODE_DPAD_LEFT: return Emulator.LEFT;
            case KeyEvent.KEYCODE_DPAD_RIGHT: return Emulator.RIGHT;
            case KeyEvent.KEYCODE_BUTTON_A:
            case KeyEvent.KEYCODE_BUTTON_B:
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_Z: return Emulator.A;
            case KeyEvent.KEYCODE_BUTTON_START:
            case KeyEvent.KEYCODE_ENTER: return Emulator.START;
            default: return 0;
        }
    }

    /** Forward physical keys to the game. */
    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        int bit = bit(event.getKeyCode());
        if (bit == 0 || view == null) return super.dispatchKeyEvent(event);
        view.key(bit, event.getAction() != KeyEvent.ACTION_UP);
        return true;
    }
}
