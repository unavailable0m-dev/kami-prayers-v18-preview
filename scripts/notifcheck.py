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
def notes():
    return sh("adb shell dumpsys notification --noredact | grep -iE 'pkg=com.kami.prayers|NotificationRecord.*kami|android.title=|icon=' | head -40")
prefs()
sh("adb shell am force-stop com.kami.prayers")
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity")
for i in range(6):
    time.sleep(6)
    sh("adb shell input tap 540 1359")
open("%s/step1.txt" % OUT, "w").write(notes())
sh("adb shell am broadcast -a com.kami.prayers.ACTION_PRAYER_NOTIFICATION -n com.kami.prayers/com.example.notification.PrayerAlarmReceiver")
time.sleep(5)
open("%s/step2.txt" % OUT, "w").write(notes())
sh("adb shell cmd statusbar expand-notifications"); time.sleep(5)
shot("n1_shade")
sh("adb shell uiautomator dump /sdcard/n.xml >/dev/null 2>&1")
sh("adb pull /sdcard/n.xml out/n1.xml >/dev/null 2>&1")
sh("adb shell cmd statusbar collapse"); time.sleep(3)
shot("n2_statusbar")
open("%s/step3.txt" % OUT, "w").write(notes())
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime' | head -40"))
print("DONE")
