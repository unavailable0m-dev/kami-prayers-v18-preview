import subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def prefs():
    open('/tmp/pw.xml','w',encoding='utf-8').write(
        "<?xml version=\'1.0\' encoding=\'utf-8\' standalone=\'yes\' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
def clear():
    sh("adb shell input tap 540 1359"); time.sleep(1)
    sh("adb shell input keyevent KEYCODE_BACK"); time.sleep(1)
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml >/dev/null 2>&1" % (OUT, n))
prefs()
sh("adb shell am force-stop com.google.android.apps.nexuslauncher")
sh("adb shell am force-stop com.kami.prayers")
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity"); time.sleep(18)
sh("adb shell input tap 540 1359"); time.sleep(2)
clear(); dump("a0"); shot("p0_prayer")
sh("adb logcat -c")
# 1. the mushaf (his "Qibla" tab)
sh("adb shell input tap 665 2224"); time.sleep(6)
clear(); dump("m1_list"); shot("m1_list")
sh("adb shell input tap 540 420"); time.sleep(6)
clear(); dump("m2_surah"); shot("m2_surah")
sh("adb shell input swipe 540 1500 540 700 250"); time.sleep(3)
clear(); shot("m3_scrolled"); dump("m3")
sh("adb shell input tap 60 180"); time.sleep(4)
clear(); shot("m4_back"); dump("m4")
# 2. the tasbih counter
sh("adb shell input tap 401 2224"); time.sleep(6)
clear(); dump("t1_dhikr"); shot("t1_dhikr")
sh("adb shell input tap 540 1250"); time.sleep(3)
clear(); shot("t2_after_tap"); dump("t2")
sh("adb shell input tap 540 1250"); time.sleep(2)
sh("adb shell input tap 540 1250"); time.sleep(2)
clear(); shot("t3_after_3taps"); dump("t3")
# 3. the adhkar side
sh("adb shell input tap 314 212"); time.sleep(5)
clear(); shot("t4_adhkar"); dump("t4")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime|kami'"))
print("DONE")
