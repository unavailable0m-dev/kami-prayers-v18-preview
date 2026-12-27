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
def alltext(xml, n=40): return [(q['text'] or q['desc'])[:26] for q in nodes(xml) if (q['text'] or q['desc'])][:n]

prefs()                      # after install, before the first launch
sh("adb shell am force-stop com.kami.prayers"); time.sleep(1)
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1"); time.sleep(10)
x=dump("start"); shot("s0_start")
print("start texts:", alltext(x, 12), flush=True)
if find(x,"تأكيد وفتح التطبيق"):
    tap(find(x,"تأكيد وفتح التطبيق")); time.sleep(4); x=dump("start2")
print("after setup:", alltext(x, 12), flush=True)
print("tracker provider registered:", "trackerwidget" in sh("adb shell dumpsys appwidget 2>/dev/null").lower(), flush=True)
print("providers kami:", [l.split('cmp:ComponentInfo{')[-1].rstrip('}') for l in sh("adb shell dumpsys appwidget 2>/dev/null").splitlines() if "com.kami.prayers" in l][:10], flush=True)
home(); time.sleep(2)
sh("adb shell input swipe 540 1750 540 1750 1300"); time.sleep(3)
x=dump("lp"); shot("s1_longpress")
print("longpress texts:", alltext(x, 25), flush=True)
n=find(x,"Widgets","الويدجت","ودجات")
print("widgets entry:", n, flush=True)
if n:
    tap(n); x=dump("picker"); shot("s2_picker")
    print("picker texts:", alltext(x, 30), flush=True)
    n=find(x,"Kami Prayers","Kami","كامي")
    tries=0
    while n is None and tries<8:
        sh("adb shell input swipe 540 1700 540 900 400"); time.sleep(2)
        x=dump("picker%d"%tries); n=find(x,"Kami Prayers","Kami","كامي"); tries+=1
    print("kami row:", n, "after", tries, "scrolls", flush=True)
    shot("s2b_picker_found")
    if n:
        tap(n); x=dump("wprev"); shot("s3_preview")
        print("preview texts:", alltext(x, 20), flush=True)
        sh("adb shell input swipe 540 1200 540 900 1600"); time.sleep(5)
home(); time.sleep(3); shot("s4_home")
d=sh("adb shell dumpsys appwidget 2>/dev/null")
print("bound tracker:", [l.strip() for l in d.splitlines() if "tracker" in l.lower()][:6], flush=True)
for cx in (450, 630):
    sh("adb shell input tap %d 900" % cx); time.sleep(2)
shot("s5_marked")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2); home(); time.sleep(2)
shot("s6_restart")
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1"); time.sleep(10)
for k in range(6):
    sh("adb shell input swipe 540 1500 540 500 250"); time.sleep(1)
time.sleep(2); shot("s7_app_row")
print("app pid:", sh("adb shell pidof com.kami.prayers").strip(), flush=True)
sh("adb shell logcat -d -b crash > out/crash.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
