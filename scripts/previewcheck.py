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
def home(): sh("adb shell input keyevent KEYCODE_HOME"); time.sleep(3)
def find(xml,*c):
    ns=nodes(xml)
    for t in c:
        for n in ns:
            if t.lower() in (n['text']+" "+n['desc']).lower(): return n
    return None
def tap(n): sh("adb shell input tap %d %d"%(n['x'],n['y'])); time.sleep(3)

print(sh("adb install -r -g test/app3.apk 2>&1 | tail -1"), flush=True)
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1"); time.sleep(9)
home()
print("providers:", [l.strip() for l in sh("adb shell dumpsys appwidget 2>/dev/null").splitlines() if "kami" in l.lower()][:4], flush=True)
sh("adb shell input swipe 540 1700 540 1700 1200"); time.sleep(3)
x=dump("lp"); shot("p1_longpress")
n=find(x,"Widgets","الويدجت","ودجات")
print("widgets entry:", n, flush=True)
if n: tap(n)
x=dump("picker"); shot("p2_picker")
n=find(x,"Kami","كامي","صلاة")
print("kami in picker:", n, flush=True)
if n:
    tap(n); x=dump("wprev"); shot("p3_preview")
    print("preview texts:", [q['text'] for q in nodes(x) if q['text']][:10], flush=True)
    sh("adb shell input swipe 540 1150 540 900 1500"); time.sleep(5)
home(); time.sleep(2); shot("p4_widget")
print("bound:", [l.strip() for l in sh("adb shell dumpsys appwidget 2>/dev/null").splitlines() if "kami" in l.lower()][:6], flush=True)
for cx in (450, 630):
    sh("adb shell input tap %d 900" % cx); time.sleep(2)
shot("p5_widget_marked")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2); home(); time.sleep(2)
shot("p6_widget_after_restart")
# --- app side
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1"); time.sleep(9)
x=dump("top"); shot("p7_top")
n=find(x,"القبلة")
print("kaaba:", n, flush=True)
if n:
    tap(n); time.sleep(5); shot("p8_qibla_panel")
    print("panel texts:", [q['text'] for q in nodes(dump("q")) if q['text']][:6], flush=True)
    c=find(dump("q"),"إغلاق")
    print("close node:", c, flush=True)
    if c: tap(c); time.sleep(3); shot("p9_after_close")
for k in range(8):
    sh("adb shell input swipe 540 1500 540 500 250"); time.sleep(1)
time.sleep(2); shot("p10_tracker_row")
print("app pid:", sh("adb shell pidof com.kami.prayers").strip(), flush=True)
sh("adb shell logcat -d -b crash > out/crash.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
