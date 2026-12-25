import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"; PP=DIR+"/prayer_times_prefs.xml"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def write_prefs(city):
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
         "    <int name=\"key_calc_method\" value=\"1\" />\n"
         "    <string name=\"key_city_name\">"+city+"</string>\n</map>\n")
    open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh(f"adb shell mkdir -p {DIR}"); sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
    sh(f"adb shell chown $(adb shell stat -c '%u:%g' /data/user/0/com.kami.prayers 2>/dev/null) {PP}")
    sh(f"adb shell chmod 660 {PP}")

def write_glass_prefs():
    DIRG="/data/user/0/com.kami.prayers/shared_prefs"; PG=DIRG+"/kami_glass_access_setup.xml"
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    open('/tmp/gw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh(f"adb shell mkdir -p {DIRG}"); sh(f"adb shell \"cp /sdcard/gw.xml {PG}\"")
    sh(f"adb shell chown $(adb shell stat -c '%u:%g' /data/user/0/com.kami.prayers 2>/dev/null) {PG}")
    sh(f"adb shell chmod 660 {PG}")

def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"',x)
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(15)
sh("adb shell settings put global hide_error_dialogs 1")
sh("adb shell settings put secure anr_show_background 0")
time.sleep(2)
write_prefs("Cairo, Egypt")
write_glass_prefs()
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
ok=False
for attempt in range(3):
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    for i in range(10):
        time.sleep(6); x=dump(f"n{attempt}_{i}"); t=texts(x)
        if any(("الفجر" in s) or ("الظهر" in s) for s in t): ok=True; break
        if any("المتابعة بدون صلاحية" in s for s in t):
            for m in re.finditer(r'<node [^>]*text="المتابعة بدون الصلاحية"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
            time.sleep(4); continue
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            for m in re.finditer(r'<node [^>]*text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
    if ok: break
def dismiss(tag):
    x=dump(tag); t=texts(x)
    for label in ("Wait","المتابعة بدون صلاحية"):
        for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); time.sleep(2)
    return t

def shot(name):
    sh("adb exec-out screencap -p > out/%s.png"%name)
    return os.path.getsize('out/%s.png'%name)

dismiss("pre")
time.sleep(1)
print("header shot bytes:", shot("header"), flush=True)
x=dump("hdr")
btn=None
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if m.group(1) in ("القبلة","Qibla"):
        a,b,c,d=map(int,m.groups()[1:]); btn=((a+c)//2,(b+d)//2); break
fallback=None
if btn is None:
    m=re.search(r'text="Cairo"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a,b,c,d=map(int,m.groups()); fallback=(min(1080-60, c+185), (b+d)//2)
if btn is None: btn=fallback or (960,240)
print("button found by content-desc:", btn is not None, "tap at", btn, flush=True)

sh("adb shell rm -f /sdcard/qibla.mp4")
rec = subprocess.Popen("adb shell screenrecord --time-limit 20 --bit-rate 6000000 /sdcard/qibla.mp4",
                       shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# wait until the recorder is actually writing
for _ in range(20):
    time.sleep(0.5)
    if sh("adb shell ls -l /sdcard/qibla.mp4 2>/dev/null").strip():
        break
time.sleep(1.5)
print("recorder started", flush=True)
opened=False
for attempt in range(4):
    sh(f"adb shell input tap {btn[0]} {btn[1]}")
    if attempt==0:
        time.sleep(0.3); shot("qibla_opening")
    time.sleep(1.6)
    t=dismiss("o%d"%attempt)
    if any("بوصلة القبلة" in s for s in t):
        opened=True
        print("panel opened on attempt", attempt, flush=True)
        break
    print("attempt", attempt, "did not open; texts:", t[:6], flush=True)
shot("qibla_open")
time.sleep(1.2)
# close: the panel's own close control if it has one, else the same button, else system back
close=None
xc=dump("c0")
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xc):
    if m.group(1) in ("إغلاق","Close"):
        a,b,c,d=map(int,m.groups()[1:]); close=((a+c)//2,(b+d)//2); break
print("close control found:", close, flush=True)
cx,cy = close if close else btn
sh(f"adb shell input tap {cx} {cy}")
time.sleep(0.3); shot("qibla_closing")
time.sleep(1.6); dismiss("c1"); shot("qibla_closed")
still = "بوصلة القبلة" in texts(dump("c2"))
print("panel still open after close tap:", still, flush=True)
if still:
    sh("adb shell input keyevent 4"); time.sleep(1.8); shot("qibla_closed")
time.sleep(2)
try: rec.terminate()
except Exception: pass
time.sleep(1)
sh("adb shell pkill -f screenrecord")
time.sleep(1)
sh("adb pull /sdcard/qibla.mp4 out/qibla.mp4 >/dev/null 2>&1")
print("video bytes:", os.path.getsize('out/qibla.mp4') if os.path.exists('out/qibla.mp4') else 0, flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
try: print("CRASH LOG:", open('out/crash.txt',encoding='utf-8',errors='replace').read()[-2000:], flush=True)
except Exception as e: print("no crash log",e,flush=True)
sh("adb logcat -d -t 300 > out/log.txt 2>/dev/null")
sh("adb logcat -d -s KamiQibla:V > out/kamiqibla.txt 2>/dev/null")
try: print("KAMIQIBLA:", open("out/kamiqibla.txt",encoding="utf-8",errors="replace").read()[-1500:], flush=True)
except Exception as e: print("no kamiqibla log",e,flush=True)
print("DONE",flush=True)
