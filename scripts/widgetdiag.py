# Why does the launcher's picker list only four of the app's eleven widgets?
import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PKG="com.kami.prayers"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
note("boot completed")
sh("adb shell settings put global hide_error_dialogs 1")
note(sh("adb install -r -g test/app3.apk").strip()[-70:])

# 1. what the framework exposes for this package
d=sh("adb shell dumpsys appwidget")
open(OUT+"/appwidget.txt","w").write(d)
prov=[l.strip() for l in d.splitlines() if "com.kami" in l and "ProviderId" in l]
note("framework providers (%d):"%len(prov))
for p in prov: note("  "+p[:160])

# 2. drive each provider once so a broken build() shows up as an exception
for cls in ["com.example.widget.PrayerArcWidgetProvider","com.example.widget.PrayerPillWidgetProvider",
            "com.kami.tracker.TrackerWidget","com.example.widget.TasbihWidgetProvider"]:
    sh("adb shell logcat -c")
    sh("adb shell am broadcast -a android.appwidget.action.APPWIDGET_UPDATE -n %s/%s"%(PKG,cls))
    time.sleep(3)
    err=sh("adb shell logcat -d -b crash")
    fat=sh("adb shell logcat -d | grep -E 'FATAL|AndroidRuntime|RemoteViews|AppWidget.*Error' | tail -8")
    note("broadcast %s -> crash bytes %d"%(cls.split(".")[-1], len(err.strip())))
    if err.strip(): note("  CRASH: "+err.replace("\n"," | ")[:400])
    if fat.strip(): note("  log: "+fat.replace("\n"," | ")[:400])

# 3. open the picker and see what the launcher says it is skipping
sh("adb shell am force-stop com.google.android.apps.nexuslauncher"); time.sleep(2)
sh("adb shell input keyevent 3"); time.sleep(8)
sh("adb shell logcat -c")
sh("adb shell input swipe 540 1150 540 1150 1200"); time.sleep(4)
sh("adb shell input tap 540 1900"); time.sleep(5)   # Widgets entry in the home menu
for i in range(4):
    sh("adb shell input swipe 540 1900 540 900 400"); time.sleep(2)
sh("adb exec-out screencap -p > %s/picker.png"%OUT)
sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1"); sh("adb pull /sdcard/u.xml %s/picker.xml >/dev/null 2>&1"%OUT)
launcher=sh("adb shell logcat -d | grep -iE 'widget|launcher3|nexuslauncher' | grep -iE 'error|skip|fail|exception|inflate' | tail -60")
open(OUT+"/launcher.log","w").write(launcher)
note("launcher complaints: %d lines"%(len(launcher.splitlines())))
for l in launcher.splitlines()[:25]: note("  "+l[:200])
open(OUT+"/notes.txt","w",encoding="utf-8").write("\n".join(notes)+"\n")
print("DONE")
