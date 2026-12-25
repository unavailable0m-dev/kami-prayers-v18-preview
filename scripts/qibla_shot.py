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
time.sleep(3)
sh("adb exec-out screencap -p > out/header.png")
x=dump("hdr")
# locate the Qibla button: content-desc on the clickable icon, else the right end of the header row
btn=None
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if m.group(1) in ("القبلة","Qibla"):
        a,b,c,d=map(int,m.groups()[1:]); btn=((a+c)//2,(b+d)//2); break
if btn is None:
    m=re.search(r'text="Cairo"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a,b,c,d=map(int,m.groups()); btn=(min(1080-60, c+180), (b+d)//2)
if btn is None: btn=(960,240)
print("button tap at",btn,flush=True)
sh("adb shell rm -f /sdcard/qibla.mp4")
sh("adb shell screenrecord --time-limit 9 --bit-rate 4000000 /sdcard/qibla.mp4 >/dev/null 2>&1 &")
time.sleep(2.0)
sh(f"adb shell input tap {btn[0]} {btn[1]}")
time.sleep(0.25); sh("adb exec-out screencap -p > out/qibla_opening.png")
time.sleep(1.6); sh("adb exec-out screencap -p > out/qibla_open.png")
t1=texts(dump("open"))
print("open screen texts:", t1[:10], flush=True)
time.sleep(1.6)
sh(f"adb shell input tap {btn[0]} {btn[1]}")
time.sleep(0.25); sh("adb exec-out screencap -p > out/qibla_closing.png")
time.sleep(1.8); sh("adb exec-out screencap -p > out/qibla_closed.png")
t2=texts(dump("closed"))
print("closed screen texts:", t2[:10], flush=True)
time.sleep(5)
sh("adb pull /sdcard/qibla.mp4 out/qibla.mp4 >/dev/null 2>&1")
print("video bytes:", os.path.getsize('out/qibla.mp4') if os.path.exists('out/qibla.mp4') else 0, flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
try: print("CRASH LOG:", open('out/crash.txt',encoding='utf-8',errors='replace').read()[-2500:], flush=True)
except Exception as e: print("no crash log",e,flush=True)
sh("adb logcat -d -t 300 > out/log.txt 2>/dev/null")
print("DONE",flush=True)
