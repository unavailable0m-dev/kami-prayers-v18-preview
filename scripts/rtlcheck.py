# RTL check: force the emulator to Arabic (his phone's layout direction), install the build,
# then screenshot the Qibla panel and the month calendar panel so both close controls and the
# card gaps can be measured on the same screen.
import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/ui.xml %s/ui_%s.xml >/dev/null 2>&1" % (OUT, tag))
    p="%s/ui_%s.xml" % (OUT, tag)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups())
        t=re.search(r'\btext="([^"]*)"', s); d=re.search(r'content-desc="([^"]*)"', s)
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else ""),desc=(d.group(1) if d else "")))
    return out
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT,n)); return os.path.getsize("%s/%s.png"%(OUT,n))
def prefs():
    open('/tmp/pw.xml','w',encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1"); sh("adb shell mkdir -p "+DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/prayer_times_prefs.xml" % DIR)
    sh("adb shell chmod 660 %s/prayer_times_prefs.xml" % DIR)
    g = DIR + "/kami_glass_access_setup.xml"
    open('/tmp/gw.xml','w',encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh('adb shell "cp /sdcard/gw.xml %s"' % g)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s" % g)
    sh("adb shell chmod 660 " + g)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
print("boot completed", flush=True)
print("locale before:", sh("adb shell getprop persist.sys.locale").strip(), sh("adb shell getprop ro.product.locale").strip(), flush=True)
sh("adb shell setprop persist.sys.locale ar-EG")
sh("adb shell settings put system system_locales ar-EG")
sh("adb shell am broadcast -a android.intent.action.LOCALE_CHANGED >/dev/null 2>&1")
time.sleep(5)
sh("adb shell stop"); time.sleep(3); sh("adb shell start")
for _ in range(60):
    time.sleep(3)
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
print("framework restarted, locale:", sh("adb shell getprop persist.sys.locale").strip(), flush=True)
time.sleep(15)
sh("adb shell settings put global hide_error_dialogs 0")
print(sh("adb install -r -g test/app3.apk").strip()[-80:], flush=True)
sh("adb shell pm disable --user 0 com.kami.prayers/com.example.notification.PrayerLiveUpdateService >/dev/null 2>&1")
sh("adb shell am force-stop com.android.launcher3 >/dev/null 2>&1")
prefs()
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -W -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1")
ready=False
for i in range(16):
    time.sleep(4); x=dump("n%d"%i); t=[n['text'] for n in nodes(x) if n['text']]
    if any("الفجر" in s or "الظهر" in s for s in t): ready=True; break
    if any("المتابعة بدون الصلاحية" in s for s in t):
        b=[n for n in nodes(x) if n['text']=="المتابعة بدون الصلاحية"]
        if b: sh("adb shell input tap %d %d" % (b[0]['x'], b[0]['y'])); time.sleep(4)
        continue
    if any("responding" in s for s in t):
        w=[n for n in nodes(x) if n['text'] in ("Wait","انتظار")]
        if w: sh("adb shell input tap %d %d" % (w[0]['x'], w[0]['y']))
        time.sleep(3)
        sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1")
print("APP READY:", ready, flush=True)
shot("main_screen")
# the Qibla panel
x=dump("hdr")
btn=[n for n in nodes(x) if n['desc'] in ("القبلة","Qibla")]
bx,by=(btn[0]['x'],btn[0]['y']) if btn else (975,244)
print("kaaba at", bx, by, flush=True)
sh("adb shell input tap %d %d" % (bx,by)); time.sleep(9)
shot("qibla_panel")
print("qibla panel text:", [n['text'] for n in nodes(dump("q1")) if n['text']][:4], flush=True)
# close it and open the month calendar
sh("adb shell input keyevent 4"); time.sleep(5)
x=dump("back")
cal=[n for n in nodes(x) if "تقويم" in (n['text'] or "")]
if cal:
    sh("adb shell input tap %d %d" % (cal[0]['x'], cal[0]['y'])); time.sleep(9)
    shot("calendar_panel")
    print("calendar text:", [n['text'] for n in nodes(dump("c1")) if n['text']][:4], flush=True)
else:
    print("no calendar button found", flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
