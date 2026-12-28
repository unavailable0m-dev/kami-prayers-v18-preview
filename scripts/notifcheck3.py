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
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def kami():
    return sh("adb shell dumpsys notification --noredact | grep -B2 -A6 'pkg=com.kami.prayers' | head -60")
prefs()
sh("adb shell am force-stop com.kami.prayers")
open("%s/a_service.txt" % OUT, "w").write(sh("adb shell am start-foreground-service -n com.kami.prayers/com.example.notification.PrayerLiveUpdateService"))
for i in range(4):
    time.sleep(5); sh("adb shell input tap 540 1359")
open("%s/b_notes.txt" % OUT, "w").write(kami())
sh("adb shell am broadcast -a android.intent.action.BOOT_COMPLETED -p com.kami.prayers")
time.sleep(6)
sh("adb shell input tap 540 1359")
open("%s/c_notes.txt" % OUT, "w").write(kami())
sh("adb shell cmd statusbar expand-notifications"); time.sleep(5)
shot("n1_shade")
sh("adb shell uiautomator dump /sdcard/n.xml >/dev/null 2>&1"); sh("adb pull /sdcard/n.xml out/n1.xml >/dev/null 2>&1")
sh("adb shell cmd statusbar collapse"); time.sleep(3)
shot("n2_statusbar")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'kami|FATAL' | tail -40"))
print("DONE")
