#!/usr/bin/env bash
# Instala o APK num emulador Android, abre o jogo, toca START e confere imagem e som.
set -eux
PKG=com.andrebismara.ecosdotempo
mkdir -p shots
adb shell settings put secure immersive_mode_confirmations confirmed
adb install "$1"
adb logcat -c
adb shell am start -W -n $PKG/.MainActivity
sleep 20
adb exec-out screencap -p > shots/titulo.png
python3 android/check_screen.py shots/titulo.png titulo
# toque real no botão START (posição proporcional à tela)
read W H < <(python3 -c 'from PIL import Image; print(*Image.open("shots/titulo.png").size)')
X=$((W - H * 22 / 100)); Y=$((H * 20 / 100))
adb shell input swipe $X $Y $X $Y 500
sleep 8
adb exec-out screencap -p > shots/vila.png
python3 android/check_screen.py shots/vila.png vila
adb logcat -d -s EcosDoTempo:I | tee shots/log.txt
grep -E "audio_peak=[1-9][0-9]{2,}" shots/log.txt
adb shell pidof $PKG
! adb logcat -d | grep -E "FATAL EXCEPTION|Fatal signal.*ecosdotempo"
