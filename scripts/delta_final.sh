#!/usr/bin/env bash
set -uxo pipefail
PHASES="${PHASES:-ACD}"
mkdir -p out
adb shell getprop ro.build.version.release | tee out/device.txt
prep_app () {
  adb install -r -g test/app.apk 2>&1 | tee -a out/install.txt
  adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow 2>&1 | tee -a out/install.txt
  for p in android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_COARSE_LOCATION android.permission.POST_NOTIFICATIONS; do
    adb shell pm grant com.kami.prayers "$p" || true
  done
  adb root || true; sleep 3
  adb shell am force-stop com.kami.prayers || true
  UID_K=$(adb shell dumpsys package com.kami.prayers | grep -m1 userId= | sed 's/.*userId=\([0-9]*\).*/\1/' | tr -d '\r')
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
}

if [ "$PHASES" != "B" ]; then
echo "=========== A: notification on its own + delta path ===========" | tee out/phase_a.txt
prep_app
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/launch.txt
sleep 15
adb shell dumpsys notification --noredact 2>/dev/null | grep -iE "kami|تحديث" | head -20 | tee out/A_notification.txt || true
adb exec-out screencap -p > out/A_0_notification.png
python3 scripts/delta_flow4.py A 2>&1 | tee -a out/phase_a.txt
adb shell dumpsys package com.kami.prayers | grep -m1 versionCode | tee -a out/phase_a.txt
adb exec-out screencap -p > out/A_final.png

fi
echo "=========== B: corrupt patch -> explicit full download ===========" | tee out/phase_b.txt
adb uninstall com.kami.prayers || true
prep_app
printf 'XXXX' | dd of=feed/patch.bin bs=1 seek=2000 conv=notrunc 2>&1 | tee -a out/phase_b.txt
python3 scripts/delta_flow4.py B 2>&1 | tee -a out/phase_b.txt
adb shell dumpsys package com.kami.prayers | grep -m1 versionCode | tee -a out/phase_b.txt
adb exec-out screencap -p > out/B_final.png

if [ "$PHASES" != "B" ]; then
echo "=========== C: notifications off -> in-app prompt ===========" | tee out/phase_c.txt
adb uninstall com.kami.prayers || true
prep_app
adb shell pm revoke com.kami.prayers android.permission.POST_NOTIFICATIONS || true
adb shell am force-stop com.kami.prayers
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/phase_c.txt
sleep 18
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_C_prompt.xml >/dev/null 2>&1
adb shell dumpsys notification --noredact 2>/dev/null | grep -c "com.kami.prayers" | tee -a out/phase_c.txt
adb exec-out screencap -p > out/C_prompt.png

echo "=========== D: offline -> silence ===========" | tee out/phase_d.txt
adb shell cmd connectivity airplane-mode enable || adb shell settings put global airplane_mode_on 1
sleep 6
adb shell am force-stop com.kami.prayers
adb logcat -c || true
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/phase_d.txt
sleep 20
python3 scripts/dismiss_anr.py D 2>&1 | tee -a out/phase_d.txt
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_D_offline.xml >/dev/null 2>&1
adb shell dumpsys notification --noredact 2>/dev/null | grep -E "NotificationRecord.*com.kami.prayers" | tee out/D_notification_records.txt || true
adb logcat -d 2>&1 | grep -E "KAMI_UPD|ANR in com.kami" | tee out/D_logcat.txt || true
adb exec-out screencap -p > out/D_offline.png

echo "=========== E: original APK offline (baseline for the ANR) ===========" | tee out/phase_e.txt
adb uninstall com.kami.prayers || true
adb install -r -g test/original.apk 2>&1 | tee -a out/phase_e.txt
adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow || true
adb root || true; sleep 3
adb shell am force-stop com.kami.prayers
adb logcat -c || true
adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tee -a out/phase_e.txt
sleep 20
python3 scripts/dismiss_anr.py E 2>&1 | tee -a out/phase_e.txt
adb logcat -d 2>&1 | grep -E "ANR in com.kami" | tee out/E_logcat.txt || true
adb exec-out screencap -p > out/E_original_offline.png
adb logcat -d 2>&1 | grep -iE "kami|AndroidRuntime|FATAL" | tail -200 > out/logcat.txt || true
fi
