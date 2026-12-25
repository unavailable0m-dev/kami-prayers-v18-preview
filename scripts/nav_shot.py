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
for attempt in range(3):
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    for i in range(10):
        time.sleep(6); x=dump(f"n{attempt}_{i}"); t=texts(x)
        if any(("الفجر" in s) or ("الظهر" in s) for s in t): break
        if any("المتابعة بدون صلاحية" in s for s in t):
            for m in re.finditer(r'<node [^>]*text="المتابعة بدون الصلاحية"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
            time.sleep(4); continue
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            for m in re.finditer(r'<node [^>]*text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
                a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
    if any(("الفجر" in s) or ("الظهر" in s) for s in texts(dump(f"chk{attempt}"))): break

sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
sh("adb logcat -d -t 400 > out/log.txt 2>/dev/null")
try:
    print("CRASH LOG:", open('out/crash.txt',encoding='utf-8',errors='replace').read()[-3000:], flush=True)
except Exception as e:
    print("no crash log", e, flush=True)

x=dump("final"); print("texts:",texts(x)[:14],flush=True)
sh("adb exec-out screencap -p > out/nav.png")
nav=[t for t in texts(x) if t in ("الإعدادات","الأذكار","المسيجة","القبلة","الصلاة","التسبيح")]
print("nav labels on screen:",nav,flush=True)
print("has QIBLA tab:", "القبلة" in nav, flush=True)
print("RESULT:", "PASS" if ("القبلة" not in nav and len(nav)>=4) else "FAIL", flush=True)
