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
sh("adb root"); time.sleep(3); sh("adb wait-for-device")
for _ in range(60):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
print("boot completed", flush=True)
time.sleep(8)
sh("adb shell settings put global hide_error_dialogs 1")
write_prefs("Cairo, Egypt")
write_glass_prefs()
act=sh("adb shell cmd package resolve-activity --brief com.kami.prayers 2>/dev/null | tail -1").strip()
print("launcher activity:", act, flush=True)
ok=False
for attempt in range(4):
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(1)
    sh("adb shell input keyevent 224"); time.sleep(1)
    sh("adb shell wm dismiss-keyguard"); time.sleep(1)
    r=subprocess.run(f"adb shell am start -W -n {act}", shell=True, text=True, capture_output=True)
    print("am start:", r.stdout.strip().replace(chr(10),' | ')[:220], r.stderr.strip()[:120], flush=True)
    for i in range(12):
        time.sleep(5); x=dump(f"n{attempt}_{i}"); t=texts(x)
        if any(("الفجر" in s) or ("الظهر" in s) for s in t): ok=True; break
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            for m in re.finditer(r'<node [^>]*text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
    print("attempt", attempt, "ok", ok, "screen texts", t[:6], flush=True)
    if ok: break
print("APP READY:", ok, flush=True)
if not ok:
    print("APP DID NOT LAUNCH - aborting", flush=True)
    sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
    sh("adb logcat -d -t 800 > out/log.txt 2>/dev/null")
    sh("adb shell pm list packages | grep kami > out/pkg.txt 2>/dev/null")
    raise SystemExit(1)
def dismiss(tag):
    x=dump(tag); t=texts(x)
    for label in ("Wait","المتابعة بدون صلاحية"):
        for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); time.sleep(2)
    return t
def shot(name):
    sh("adb exec-out screencap -p > out/%s.png"%name)
    return os.path.getsize('out/%s.png'%name)
def find_desc(x,names):
    for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        if m.group(1) in names:
            a,b,c,d=map(int,m.groups()[1:]); return ((a+c)//2,(b+d)//2)
    return None
dismiss("pre"); time.sleep(1)
print("header shot bytes:", shot("header"), flush=True)
x=dump("hdr")
btn=find_desc(x,("القبلة","Qibla"))
if btn is None:
    m=re.search(r'text="Cairo"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a,b,c,d=map(int,m.groups()); btn=(min(1080-60,c+185),(b+d)//2)
if btn is None: btn=(960,240)
print("kaaba button at", btn, flush=True)
# --- rehearsal: open once to learn where the panel's close control sits, then close again
opened=False
for attempt in range(4):
    sh(f"adb shell input tap {btn[0]} {btn[1]}"); time.sleep(2.2)
    t=dismiss("r%d"%attempt)
    if any("بوصلة القبلة" in s for s in t): opened=True; print("rehearsal opened on attempt",attempt,flush=True); break
    print("rehearsal attempt",attempt,"no panel;",t[:5],flush=True)
close=find_desc(dump("rclose"),("إغلاق","Close"))
print("close control at", close, flush=True)
if opened:
    cx,cy = close if close else btn
    sh(f"adb shell input tap {cx} {cy}"); time.sleep(2.5)
    if "بوصلة القبلة" in texts(dump("rclosed")):
        sh("adb shell input keyevent 4"); time.sleep(2.5)
    print("back to closed state:", "بوصلة القبلة" not in texts(dump("rstate")), flush=True)
# --- recorded pass: open, hold, close. No UI dumps while recording (they stall the emulator),
# fixed waits long enough for this emulator's tap-to-render latency.
sh("adb shell rm -f /sdcard/qibla.mp4")
rec = subprocess.Popen("adb shell screenrecord --time-limit 26 --bit-rate 8000000 /sdcard/qibla.mp4",
                       shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(20):
    time.sleep(0.5)
    if sh("adb shell ls -l /sdcard/qibla.mp4 2>/dev/null").strip(): break
time.sleep(2.0)
print("recorder started", flush=True)
sh(f"adb shell input tap {btn[0]} {btn[1]}")
time.sleep(8.0)
shot("qibla_open")
time.sleep(2.0)
cx,cy = close if close else btn
print("closing at", cx, cy, flush=True)
sh(f"adb shell input tap {cx} {cy}")
time.sleep(8.0)
shot("qibla_closed")
try:
    rec.wait(timeout=60)
except Exception as e:
    print("recorder wait:", e, flush=True)
time.sleep(2)
still = "بوصلة القبلة" in texts(dump("final"))
print("panel still open at the end:", still, flush=True)
if still:
    sh(f"adb shell input tap {cx} {cy}"); time.sleep(4)
    print("after second close tap, still open:", "بوصلة القبلة" in texts(dump("final2")), flush=True)
sh("adb pull /sdcard/qibla.mp4 out/qibla.mp4 >/dev/null 2>&1")
print("video bytes:", os.path.getsize('out/qibla.mp4') if os.path.exists('out/qibla.mp4') else 0, flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
    sh("adb logcat -d -t 800 > out/log.txt 2>/dev/null")
    sh("adb shell pm list packages | grep kami > out/pkg.txt 2>/dev/null")
    raise SystemExit(1)
def dismiss(tag):
    x=dump(tag); t=texts(x)
    for label in ("Wait","المتابعة بدون صلاحية"):
        for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); time.sleep(2)
    return t
def shot(name):
    sh("adb exec-out screencap -p > out/%s.png"%name)
    return os.path.getsize('out/%s.png'%name)
def find_desc(x,names):
    for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        if m.group(1) in names:
            a,b,c,d=map(int,m.groups()[1:]); return ((a+c)//2,(b+d)//2)
    return None
dismiss("pre"); time.sleep(1)
print("header shot bytes:", shot("header"), flush=True)
x=dump("hdr")
btn=find_desc(x,("القبلة","Qibla"))
if btn is None:
    m=re.search(r'text="Cairo"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a,b,c,d=map(int,m.groups()); btn=(min(1080-60,c+185),(b+d)//2)
if btn is None: btn=(960,240)
print("kaaba button at", btn, flush=True)
# --- rehearsal: open once to learn where the panel's close control sits, then close again
opened=False
for attempt in range(4):
    sh(f"adb shell input tap {btn[0]} {btn[1]}"); time.sleep(2.2)
    t=dismiss("r%d"%attempt)
    if any("بوصلة القبلة" in s for s in t): opened=True; print("rehearsal opened on attempt",attempt,flush=True); break
    print("rehearsal attempt",attempt,"no panel;",t[:5],flush=True)
close=find_desc(dump("rclose"),("إغلاق","Close"))
print("close control at", close, flush=True)
if opened:
    cx,cy = close if close else btn
    sh(f"adb shell input tap {cx} {cy}"); time.sleep(2.5)
    if "بوصلة القبلة" in texts(dump("rclosed")):
        sh("adb shell input keyevent 4"); time.sleep(2.5)
    print("back to closed state:", "بوصلة القبلة" not in texts(dump("rstate")), flush=True)
# --- recorded pass: open, hold, close, at real speed. The recorder stops itself so the mp4 is finalised.
sh("adb shell rm -f /sdcard/qibla.mp4")
rec = subprocess.Popen("adb shell screenrecord --time-limit 15 --bit-rate 8000000 /sdcard/qibla.mp4",
                       shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(20):
    time.sleep(0.5)
    if sh("adb shell ls -l /sdcard/qibla.mp4 2>/dev/null").strip(): break
time.sleep(1.5)
print("recorder started", flush=True)
sh(f"adb shell input tap {btn[0]} {btn[1]}")
time.sleep(3.0)
shot("qibla_open")
time.sleep(1.5)
cx,cy = close if close else btn
sh(f"adb shell input tap {cx} {cy}")
time.sleep(2.5)
shot("qibla_closed")
try:
    rec.wait(timeout=40)
except Exception as e:
    print("recorder wait:", e, flush=True)
time.sleep(2)
still = "بوصلة القبلة" in texts(dump("final"))
print("panel still open at the end:", still, flush=True)
sh("adb pull /sdcard/qibla.mp4 out/qibla.mp4 >/dev/null 2>&1")
print("video bytes:", os.path.getsize('out/qibla.mp4') if os.path.exists('out/qibla.mp4') else 0, flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
sh("adb logcat -d -t 300 > out/log.txt 2>/dev/null")
sh("adb logcat -d -s KamiQibla:V > out/kamiqibla.txt 2>/dev/null")
try: print("KAMIQIBLA:", open("out/kamiqibla.txt",encoding="utf-8",errors="replace").read()[-800:], flush=True)
except Exception as e: print("no kamiqibla log",e,flush=True)
print("DONE",flush=True)
