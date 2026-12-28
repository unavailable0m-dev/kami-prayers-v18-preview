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
def find(xml,*c):
    ns=nodes(xml)
    for t in c:
        for n in ns:
            if t.lower() in (n['text']+" "+n['desc']).lower(): return n
    return None
def tap(n): sh("adb shell input tap %d %d"%(n['x'],n['y'])); time.sleep(4)
prefs()
sh("adb shell pm disable --user 0 com.kami.prayers/com.example.notification.PrayerLiveUpdateService")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1")
ok=False
for i in range(14):
    x=dump("b%d"%i)
    if find(x,"الفجر","Fajr"): ok=True; break
    time.sleep(5)
print("prayer page:", ok, flush=True)
n=find(x,"ذِكر","ذكر")
print("dhikr tab:", n, flush=True)
if n:
    tap(n); time.sleep(6); shot("d1_dhikr")
    x=dump("d1"); print("dhikr texts:", [q['text'] for q in nodes(x) if q['text']][:8], flush=True)
    a=find(x,"أذكار")
    print("adhkar pill:", a, flush=True)
    if a:
        tap(a); time.sleep(6); shot("d2_adhkar")
        print("adhkar texts:", [q['text'] for q in nodes(dump("d2")) if q['text']][:8], flush=True)
    t=find(dump("d3"),"تسبيح")
    if t:
        tap(t); time.sleep(5); shot("d3_tasbih")
sh("adb shell logcat -d -b crash > out/crash.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
