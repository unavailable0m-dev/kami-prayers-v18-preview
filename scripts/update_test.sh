#!/usr/bin/env bash
set -uxo pipefail
mkdir -p out
adb shell getprop ro.build.version.release | tee out/device.txt
adb install -r -g test/app.apk 2>&1 | tee -a out/install.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName' | head -4 | tee -a out/install.txt
adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow 2>&1 | tee -a out/install.txt
for p in android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_COARSE_LOCATION android.permission.POST_NOTIFICATIONS; do adb shell pm grant com.kami.prayers "$p" || true; done
adb emu geo fix 31.0019 30.7885 || true
adb logcat -c || true
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/launch.txt
sleep 20
adb exec-out screencap -p > out/10_launch.png
python3 scripts/tour.py 2>&1 | tail -60 | tee out/tour.txt
adb shell am start -W -n com.kami.prayers/com.kami.updater.UpdateActivity 2>&1 | tee -a out/update.txt
sleep 6
adb exec-out screencap -p > out/20_update_screen.png
python3 scripts/update_flow.py 2>&1 | tee -a out/update.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode' | head -2 | tee -a out/update.txt
adb exec-out screencap -p > out/30_final.png
adb logcat -d 2>&1 | grep -iE 'kami|AndroidRuntime|FATAL|PackageInstaller' | tail -400 > out/logcat.txt || true
