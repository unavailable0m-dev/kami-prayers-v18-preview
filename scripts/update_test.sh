#!/usr/bin/env bash
set -uxo pipefail
mkdir -p out
adb shell getprop ro.build.version.release | tee out/device.txt
adb install -r -g test/app.apk 2>&1 | tee -a out/install.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName' | head -4 | tee -a out/install.txt
adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow 2>&1 | tee -a out/install.txt
for p in android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_COARSE_LOCATION android.permission.POST_NOTIFICATIONS; do adb shell pm grant com.kami.prayers "$p" || true; done
adb root || true
sleep 3
adb shell am force-stop com.kami.prayers || true
UID_K=$(adb shell dumpsys package com.kami.prayers | grep -m1 userId= | sed 's/.*userId=\([0-9]*\).*/\1/' | tr -d '\r')
echo "app uid: $UID_K" | tee -a out/install.txt
cat > /tmp/prefs.xml <<'XML'
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <boolean name="prayer_setup_confirmed_v1" value="true" />
    <string name="key_city_name">Tanta, Egypt</string>
    <string name="key_calc_method">EGYPTIAN</string>
</map>
XML
adb shell "mkdir -p /data/data/com.kami.prayers/shared_prefs"
adb push /tmp/prefs.xml /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml
adb shell "chown $UID_K:$UID_K /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml; chmod 660 /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml; restorecon -R /data/data/com.kami.prayers/shared_prefs; ls -lZ /data/data/com.kami.prayers/shared_prefs" | tee -a out/install.txt
adb emu geo fix 31.0019 30.7885 || true
adb logcat -c || true
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/launch.txt
sleep 15
adb exec-out screencap -p > out/10_launch.png
adb exec-out screencap -p > out/20_after_dismiss.png
python3 scripts/flow.py 2>&1 | tee out/update.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode' | head -2 | tee -a out/update.txt
adb exec-out screencap -p > out/99_final.png
adb logcat -d 2>&1 | grep -iE 'kami|AndroidRuntime|FATAL|PackageInstaller|DownloadManager' | tail -400 > out/logcat.txt || true
