#!/usr/bin/env bash
# Delta-update test on Android 15.
# Phase A: install the delta-capable build (versionCode 11), serve a v12 feed with a real patch,
#          drive the About row -> update -> install; the app must take the patch path.
# Phase B: reinstall the same build, corrupt the patch file, drive it again; the app must fall
#          back to the full APK and still reach versionCode 12.
set -uxo pipefail
PHASES="${PHASES:-AB}"
mkdir -p out

adb shell getprop ro.build.version.release | tee out/device.txt

prep_app () {
  adb install -r -g test/app.apk 2>&1 | tee -a out/install.txt
  adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName' | head -4 | tee -a out/install.txt
  adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow 2>&1 | tee -a out/install.txt
  for p in android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_COARSE_LOCATION android.permission.POST_NOTIFICATIONS; do
    adb shell pm grant com.kami.prayers "$p" || true
  done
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
  adb shell "chown $UID_K:$UID_K /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml; chmod 660 /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml; restorecon -R /data/data/com.kami.prayers/shared_prefs"
  adb emu geo fix 31.0019 30.7885 || true
  adb logcat -c || true
  adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/launch.txt
  sleep 12
}

if [ "$PHASES" = "AB" ] || [ "$PHASES" = "A" ]; then
echo "================ PHASE A: delta path ================" | tee out/phase_a.txt
prep_app
sleep 12
adb shell dumpsys notification --noredact 2>/dev/null | grep -iE "kami|تحديث" | head -20 | tee out/A_notification.txt || true
adb exec-out screencap -p > out/A_0_notification.png
python3 scripts/delta_flow3.py A 2>&1 | tee -a out/phase_a.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode' | head -2 | tee -a out/phase_a.txt
adb exec-out screencap -p > out/A_final.png
adb logcat -d 2>&1 | grep -iE 'kami|AndroidRuntime|FATAL|PackageInstaller' | tail -300 > out/A_logcat.txt || true
fi

echo "================ PHASE B: corrupted patch -> fallback ================" | tee out/phase_b.txt
adb uninstall com.kami.prayers || true
prep_app
printf 'XXXX' | dd of=feed/patch.bin bs=1 seek=2000 conv=notrunc 2>&1 | tee -a out/phase_b.txt
sha256sum feed/patch.bin | tee -a out/phase_b.txt
python3 scripts/delta_flow3.py B 2>&1 | tee -a out/phase_b.txt
adb shell dumpsys package com.kami.prayers | grep -E 'versionCode' | head -2 | tee -a out/phase_b.txt
adb exec-out screencap -p > out/B_final.png
adb logcat -d 2>&1 | grep -iE 'kami|AndroidRuntime|FATAL|PackageInstaller' | tail -300 > out/B_logcat.txt || true
