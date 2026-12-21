#!/usr/bin/env bash
set -uxo pipefail
mkdir -p out

echo "== device info" | tee out/device.txt
adb shell getprop ro.build.version.release 2>&1 | tee -a out/device.txt
adb shell getprop ro.build.version.sdk 2>&1 | tee -a out/device.txt
adb shell getprop ro.product.model 2>&1 | tee -a out/device.txt
adb shell wm size 2>&1 | tee -a out/device.txt
adb shell wm density 2>&1 | tee -a out/device.txt

adb shell settings put global window_animation_scale 0 || true
adb shell settings put global transition_animation_scale 0 || true
adb shell settings put global animator_duration_scale 0 || true
adb shell input keyevent KEYCODE_WAKEUP || true
adb shell wm dismiss-keyguard || true
adb shell svc power stayon true || true

echo "== install" | tee out/install.txt
adb install -r -g app.apk 2>&1 | tee -a out/install.txt
adb shell pm list packages 2>&1 | grep -i kami | tee -a out/install.txt
adb shell dumpsys package com.kami.prayers 2>&1 | grep -E 'versionName|versionCode|targetSdk|minSdk' | head -10 | tee -a out/install.txt

for p in android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_COARSE_LOCATION android.permission.POST_NOTIFICATIONS; do
  adb shell pm grant com.kami.prayers "$p" 2>&1 | tee -a out/install.txt
done

adb emu geo fix 31.0019 30.7885 || true   # Tanta, Egypt (lon lat)
adb logcat -c || true
ACT=$(adb shell cmd package resolve-activity --brief com.kami.prayers | tail -1 | tr -d '\r')
echo "launcher activity: $ACT" | tee out/launch.txt
adb shell am start -W -n "$ACT" 2>&1 | tee -a out/launch.txt
sleep 20
adb exec-out screencap -p > out/01_launch.png
echo "pid after launch: $(adb shell pidof com.kami.prayers)" | tee -a out/launch.txt

python3 scripts/tour.py

adb logcat -d 2>&1 | grep -iE 'kami|AndroidRuntime|FATAL' | tail -300 > out/logcat.txt || true
echo "== done"
