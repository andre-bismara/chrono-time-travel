package com.andrebismara.ecosdotempo;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.util.Log;
import android.view.MotionEvent;
import android.view.SurfaceHolder;
import android.view.SurfaceView;

/** Tela do jogo: imagem, som e botões de toque. */
final class GameView extends SurfaceView implements SurfaceHolder.Callback, Runnable {
    private static final String TAG = "EcosDoTempo";
    private final Bitmap frame = Bitmap.createBitmap(256, 224, Bitmap.Config.RGB_565);
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final int sampleRate;
    private volatile boolean running;
    private volatile int touchPad, keyPad;
    private Thread thread;

    /** Create the view and keep the screen on. */
    GameView(Context context, int sampleRate) {
        super(context);
        this.sampleRate = sampleRate;
        getHolder().addCallback(this);
        setKeepScreenOn(true);
    }

    /** Set or clear a button from a keyboard or gamepad. */
    void key(int bit, boolean down) {
        keyPad = down ? keyPad | bit : keyPad & ~bit;
    }

    /** Release every button. */
    void releaseAll() {
        keyPad = 0;
        touchPad = 0;
    }

    // posições dos botões, proporcionais à altura da tela
    /** Button positions, proportional to the screen height. */
    private float radius() { return getHeight() * 0.17f; }
    private float padX() { return getHeight() * 0.22f; }
    private float padY() { return getHeight() * 0.70f; }
    private float rightX() { return getWidth() - getHeight() * 0.22f; }
    private float aRadius() { return getHeight() * 0.12f; }
    private float startY() { return getHeight() * 0.20f; }

    /** Convert touches into pressed buttons. */
    @Override
    public boolean onTouchEvent(MotionEvent e) {
        int pad = 0;
        int action = e.getActionMasked();
        if (action != MotionEvent.ACTION_UP && action != MotionEvent.ACTION_CANCEL) {
            for (int i = 0; i < e.getPointerCount(); i++) {
                if (action == MotionEvent.ACTION_POINTER_UP && i == e.getActionIndex()) continue;
                float x = e.getX(i), y = e.getY(i);
                float dx = x - padX(), dy = y - padY();
                if (Math.hypot(dx, dy) < radius() * 1.5f && Math.hypot(dx, dy) > radius() * 0.15f) {
                    if (Math.abs(dx) > Math.abs(dy)) pad |= dx < 0 ? Emulator.LEFT : Emulator.RIGHT;
                    else pad |= dy < 0 ? Emulator.UP : Emulator.DOWN;
                }
                if (Math.hypot(x - rightX(), y - padY()) < aRadius() * 1.6f) pad |= Emulator.A;
                if (Math.hypot(x - rightX(), y - startY()) < aRadius() * 1.3f) pad |= Emulator.START;
            }
        }
        touchPad = pad;
        return true;
    }

    /** Draw the on-screen controls. */
    private void drawButtons(Canvas c, int pad) {
        float r = radius(), x = padX(), y = padY(), w = r * 0.36f;
        paint.setColor(Color.argb(70, 255, 255, 255));
        c.drawRoundRect(x - r, y - w, x + r, y + w, w / 2, w / 2, paint);
        c.drawRoundRect(x - w, y - r, x + w, y + r, w / 2, w / 2, paint);
        paint.setTextAlign(Paint.Align.CENTER);
        button(c, "A", rightX(), padY(), aRadius(), (pad & Emulator.A) != 0);
        button(c, "START", rightX(), startY(), aRadius() * 0.75f, (pad & Emulator.START) != 0);
    }

    /** Draw one round button. */
    private void button(Canvas c, String label, float x, float y, float r, boolean pressed) {
        paint.setColor(Color.argb(pressed ? 160 : 70, 255, 255, 255));
        c.drawCircle(x, y, r, paint);
        paint.setColor(Color.WHITE);
        paint.setTextSize(label.length() > 1 ? r * 0.45f : r * 0.8f);
        c.drawText(label, x, y - (paint.ascent() + paint.descent()) / 2, paint);
    }

    /** Emulation loop: run a frame, draw it, play audio and pace to 60 fps. */
    @Override
    public void run() {
        int minimum = AudioTrack.getMinBufferSize(sampleRate,
                AudioFormat.CHANNEL_OUT_STEREO, AudioFormat.ENCODING_PCM_16BIT);
        AudioTrack track = new AudioTrack.Builder()
                .setAudioAttributes(new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_GAME).build())
                .setAudioFormat(new AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(sampleRate)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build())
                .setBufferSizeInBytes(Math.max(minimum, sampleRate / 10 * 4))
                .build();
        track.play();
        short[] audio = new short[8192];
        Rect screen = new Rect();
        Paint sharp = new Paint(); // sem filtro: pixels nítidos
        long frames = 0, next = System.nanoTime();
        int peak = 0;
        while (running) {
            int pad = touchPad | keyPad;
            int n = Emulator.run(pad, frame, audio);
            for (int i = 0; i < n; i++) peak = Math.max(peak, Math.abs(audio[i]));
            Canvas c = getHolder().lockCanvas();
            if (c != null) {
                int h = c.getHeight(), w = Math.min(c.getWidth(), h * 4 / 3);
                h = w * 3 / 4;
                int left = (c.getWidth() - w) / 2, top = (c.getHeight() - h) / 2;
                screen.set(left, top, left + w, top + h);
                c.drawColor(Color.BLACK);
                c.drawBitmap(frame, null, screen, sharp);
                drawButtons(c, pad);
                getHolder().unlockCanvasAndPost(c);
            }
            if (n > 0) track.write(audio, 0, n);
            // limita a 60 quadros por segundo mesmo se o áudio não segurar o ritmo
            next += 16_639_267L;
            long wait = next - System.nanoTime();
            if (wait > 0) {
                try { Thread.sleep(wait / 1_000_000L, (int) (wait % 1_000_000L)); }
                catch (InterruptedException e) { break; }
            } else if (wait < -100_000_000L) {
                next = System.nanoTime();
            }
            if (++frames % 120 == 0) Log.i(TAG, "frames=" + frames + " audio_peak=" + peak);
        }
        track.release();
    }

    /** Start the emulation thread. */
    @Override
    public void surfaceCreated(SurfaceHolder holder) {
        running = true;
        thread = new Thread(this, "emulator");
        thread.start();
    }

    /** Nothing to do on resize. */
    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {}

    /** Stop the thread and release buttons. */
    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {
        running = false;
        try { thread.join(); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        releaseAll();
    }
}
