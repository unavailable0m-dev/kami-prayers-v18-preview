import subprocess, time, os, re
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml >/dev/null 2>&1" % (OUT, n))
    p = "%s/%s.xml" % (OUT, n)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def focus(): return sh("adb shell dumpsys window | grep -E 'mCurrentFocus|mFocusedApp' | head -2")
def prefs():
    open('/tmp/pw.xml','w',encoding='utf-8').write(
        "<?xml version=\'1.0\' encoding=\'utf-8\' standalone=\'yes\' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_pres.xml"' % DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
def ensure_app():
    for i in range(4):
        f = focus()
        if "com.kami.prayers" in f: return True
        x = dump("chk")
        if "isn't responding" in x:
            sh("adb shell input tap 540 1359"); time.sleep(2); continue
        sh("adb shell am start -n com.kami.prayers/com.example.MainActivity"); time.sleep(8)
    return "com.kami.prayers" in focus()
prefs()
sh("adb shell am force-stop com.kami.prayers")
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity"); time.sleep(20)
ensure_app(); dump("a0"); shot("p0_prayer")
open("%s/focus0.txt" % OUT, "w").write(focus())
# mushaf tab
ensure_app()
sh("adb shell input tap 665 2224"); time.sleep(6)
ensure_app(); x = dump("m1_list"); shot("m1_list")
open("%s/m1.txt" % OUT, "w").write(x[:4000])
# first surah row
ensure_app()
sh("adb shell input tap 540 420"); time.sleep(6)
ensure_app(); x = dump("m2_surah"); shot("m2_surah")
open("%s/m2.txt" % OUT, "w").write(x[:4000])
sh("adb shell input swipe 540 1500 540 700 250"); time.sleep(3)
ensure_app(); x = dump("m3"); shot("m3_scrolled")
open("%s/m3.txt" % OUT, "w").write(x[:4000])
# dhikr tab
ensure_app()
sh("adb shell input tap 401 2224"); time.sleep(6)
ensure_app(); x = dump("t1_dhikr"); shot("t1_dhikr")
open("%s/t1.txt" % OUT, "w").write(x[:4000])
for i in range(3):
    sh("adb shell input tap 540 1250"); time.sleep(2)
ensure_app(); x = dump("t2"); shot("t2_after_taps")
open("%s/t2.txt" % OUT, "w").write(x[:4000])
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime' | head -30"))
print("DONE")
