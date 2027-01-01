#!/bin/bash
# Instala cada APK, lo abre y dice que pantalla quedo al frente: la de la app o la del navegador.
mkdir -p salida
n=0
while read -r nombre pkg url; do
  [ -z "$nombre" ] && continue
  n=$((n+1))
  echo "=== $nombre ($pkg)"
  curl -fsSL -o "$nombre.apk" "$url" || { echo "no se descargo"; continue; }
  adb uninstall "$pkg" >/dev/null 2>&1
  adb install -r "$nombre.apk"
  adb logcat -c
  adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
  for s in 15 30; do
    sleep 15
    echo "--- a los $s s, al frente:"
    adb shell dumpsys activity activities | grep -E "topResumedActivity|mResumedActivity" | head -2
    adb exec-out screencap -p > "salida/$nombre-$s.png"
  done
  adb shell uiautomator dump /sdcard/v.xml >/dev/null 2>&1
  adb pull /sdcard/v.xml "salida/$nombre.xml" >/dev/null 2>&1
  echo "--- textos en pantalla:"
  grep -o 'text="[^"]\+"' "salida/$nombre.xml" | sort -u | head -40
  echo "--- salidas al navegador:"
  adb logcat -d | grep -E "START u0.*android.intent.action.VIEW" | cut -c1-260 | head -5
  adb logcat -d | grep -iE "Capacitor|chromium" | cut -c1-260 > "salida/$nombre.log"
  adb shell input keyevent KEYCODE_HOME
done < apks.txt
true
