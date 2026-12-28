import subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def prefs():
    open('/tmp/pw.xml','w',encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml >/dev/null 2>&1" % (OUT, n))
prefs()
sh("adb shell am force-stop com.kami.prayers")
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity"); time.sleep(18)
for _ in range(3):
    sh("adb shell input tap 540 1359"); time.sleep(3)
dump("a0"); shot("p0_prayer")
for _ in range(2):
    sh("adb shell input tap 540 1359"); time.sleep(2)
sh("adb shell input tap 665 2224"); time.sleep(6)
shot("b1_mushaf_top"); dump("u1_top")
for i in range(10):
    sh("adb shell input swipe 540 1800 540 500 250"); time.sleep(2)
    sh("adb shell input tap 540 1359"); time.sleep(1)
shot("b2_mushaf_end"); dump("u2_end")
sh("adb shell input tap 900 2224"); time.sleep(5)
sh("adb shell dumpsys gfxinfo com.kami.prayers reset")
for i in range(4):
    sh("adb shell input swipe 540 1750 540 750 240"); time.sleep(1)
    sh("adb shell input swipe 540 750 540 1750 240"); time.sleep(1)
open("%s/gfx.txt" % OUT, "w").write(sh("adb shell dumpsys gfxinfo com.kami.prayers"))
open("%s/gfx_frames.txt" % OUT, "w").write(sh("adb shell dumpsys gfxinfo com.kami.prayers framestats"))
shot("p1_after"); dump("u3_after")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime'"))
print("DONE")
