import re, subprocess, time, os, sys
OUT="out"; os.makedirs(OUT, exist_ok=True)
_log = open(os.path.join(OUT,'harness.log'),'w',encoding='utf-8',buffering=1)
class _Tee:
    def __init__(self,*fs): self.fs=fs
    def write(self,x):
        for f in self.fs: f.write(x)
    def flush(self):
        for f in self.fs: f.flush()
sys.stdout = _Tee(sys.__stdout__, _log)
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
sh("adb shell settings put global hide_error_dialogs 0")
write_prefs("Cairo, Egypt")
write_glass_prefs()
act=sh("adb shell cmd package resolve-activity --brief com.kami.prayers 2>/dev/null | tail -1").strip()
print("launcher activity:", act, flush=True)
ok=False
for attempt in range(3):
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(1)
    sh("adb shell input keyevent 224"); time.sleep(1)
    sh("adb shell wm dismiss-keyguard"); time.sleep(1)
    m=subprocess.run("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1", shell=True, text=True, capture_output=True)
    print("attempt",attempt,"monkey rc",m.returncode,(m.stdout or '').strip()[:160],(m.stderr or '').strip()[:160], flush=True)
    if act:
        r=subprocess.run(f"adb shell am start -W -n {act}", shell=True, text=True, capture_output=True)
        print("attempt",attempt,"am start rc",r.returncode,(r.stdout or '').strip().replace(chr(10),' | ')[:260],(r.stderr or '').strip()[:200], flush=True)
    print("focus:", sh("adb shell dumpsys window 2>/dev/null | grep -m1 mCurrentFocus").strip(), flush=True)
    for i in range(36):
        time.sleep(5); x=dump(f"n{attempt}_{i}"); t=texts(x)
        if any(("الفجر" in s) or ("الظهر" in s) for s in t): ok=True; break
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            for mm in re.finditer(r'<node [^>]*text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,mm.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
    print("attempt", attempt, "ok", ok, "focus", sh("adb shell dumpsys window 2>/dev/null | grep -m1 mCurrentFocus").strip(), "texts", t[:6], flush=True)
    if ok: break
    print("---- crash buffer ----", flush=True)
    print(sh("adb logcat -d -b crash -t 200 2>/dev/null")[-3000:], flush=True)
    print("---- exit info ----", flush=True)
    print(sh("adb shell dumpsys activity exit-info com.kami.prayers 2>/dev/null")[:3000], flush=True)
    print("---- app log ----", flush=True)
    print(sh("adb logcat -d -t 200 2>/dev/null | grep -i -E 'kami|AndroidRuntime|FATAL' | tail -40"), flush=True)
    sh("adb exec-out screencap -p > out/attempt%d.png"%attempt)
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
def ensure_no_anr(tag, rounds=8):
    """Tap Wait on any ANR dialog until none is showing. Returns True when clear."""
    clear = False
    for k in range(rounds):
        x = dump(f"{tag}_anr{k}"); t = texts(x)
        anr = any(("isn't responding" in s) or ("not responding" in s) for s in t)
        if not anr:
            clear = True
            break
        hit = None
        for m in re.finditer(r'<node [^>]*text="(?:Wait|انتظار)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a,b,c,d = map(int, m.groups()); hit = ((a+c)//2, (b+d)//2); break
        print("  ANR up (%s round %d), tapping %s" % (tag, k, hit), flush=True)
        if hit:
            sh(f"adb shell input tap {hit[0]} {hit[1]}")
        time.sleep(6)
    print("  ANR clear (%s): %s" % (tag, clear), flush=True)
    return clear

ensure_no_anr("pre0")
dismiss("pre"); time.sleep(1)
ensure_no_anr("pre1")
print("header shot bytes:", shot("header"), flush=True)
# the updater job must be registered even when nothing was tapped
sh("adb shell dumpsys jobscheduler > out/jobs.txt 2>/dev/null")
j=sh("adb shell dumpsys jobscheduler 2>/dev/null | grep -i -B2 -A6 kami")
print("---- jobscheduler kami ----", flush=True)
print(j[:1500], flush=True)
open('out/jobs_kami.txt','w',encoding='utf-8').write(j)
x=dump("hdr")
btn=find_desc(x,("القبلة","Qibla"))
if btn is None:
    m=re.search(r'text="Cairo"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a,b,c,d=map(int,m.groups()); btn=(min(1080-60,c+185),(b+d)//2)
if btn is None: btn=(960,240)
print("kaaba button at", btn, flush=True)
# the month calendar's own card, for the size comparison
cal=None
for m in re.finditer(r'<node [^>]*text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if ("تقويم" in m.group(1)) or ("Calendar" in m.group(1)):
        a,b,c,d=map(int,m.groups()[1:]); cal=((a+c)//2,(b+d)//2); break
print("calendar button at", cal, flush=True)
if cal:
    sh(f"adb shell input tap {cal[0]} {cal[1]}"); time.sleep(7)
    shot("calendar_open")
    sh("adb shell input keyevent 4"); time.sleep(6)
    print("back on the prayer screen:", any(("الفجر" in t) for t in texts(dump("cal1"))), flush=True)
# --- rehearsal: one open, then close with the X, so the recorded pass starts closed
ensure_no_anr("pre2")
sh(f"adb shell input tap {btn[0]} {btn[1]}"); time.sleep(9)
ensure_no_anr("reh")
close=(968,243)
print("close control at", close, flush=True)
sh(f"adb shell input tap {close[0]} {close[1]}"); time.sleep(7)
print("rehearsal done", flush=True)
# --- recorded pass: open, hold, close. No UI dumps while recording (they stall the emulator),
# fixed waits long enough for this emulator's tap-to-render latency.
ensure_no_anr("pre3")
sh("adb shell rm -f /sdcard/qibla.mp4")
rec = subprocess.Popen("adb shell screenrecord --size 360x800 --time-limit 14 --bit-rate 800000 /sdcard/qibla.mp4",
                       shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(20):
    time.sleep(0.5)
    if sh("adb shell ls -l /sdcard/qibla.mp4 2>/dev/null").strip(): break
time.sleep(2.0)
print("recorder started", flush=True)
sh(f"adb shell input tap {btn[0]} {btn[1]}")
time.sleep(9.0)
shot("qibla_open")
time.sleep(1.0)
cx,cy = close if close else btn
print("closing at", cx, cy, flush=True)
sh(f"adb shell input tap {cx} {cy}")
time.sleep(4.0)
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
sh("adb logcat -d -t 300 > out/log.txt 2>/dev/null")
sh("adb logcat -d -s KamiQibla:V > out/kamiqibla.txt 2>/dev/null")
try: print("KAMIQIBLA:", open("out/kamiqibla.txt",encoding="utf-8",errors="replace").read()[-800:], flush=True)
except Exception as e: print("no kamiqibla log",e,flush=True)
print("DONE",flush=True)
