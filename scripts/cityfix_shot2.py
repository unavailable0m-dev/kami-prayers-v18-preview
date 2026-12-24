import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"; PP=DIR+"/prayer_times_prefs.xml"; REF=DIR+"/kami_widget_glass.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1")); return m.group(1) if m else None
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"',x)
def tap_label(x,label):
    for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x):
        a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); return True
    return False
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(3)
xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
     "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
     "    <string name=\"key_city_name\">"+BAD+"</string>\n"
     "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
owner=sh(f"adb shell stat -c '%u:%g' {REF} 2>/dev/null").strip()
ctx=sh(f"adb shell ls -Z {REF} 2>/dev/null").split()
if owner: sh(f"adb shell chown {owner} {PP}")
sh(f"adb shell chmod 660 {PP}")
if ctx: sh(f"adb shell chcon {ctx[0]} {PP} 2>/dev/null || true")
print("wrote city:", city(), flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2); sh("adb logcat -c")
sh("adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tail -2")
time.sleep(12)
for attempt in range(6):
    x=dump("a%d"%attempt); t=texts(x)
    print(attempt, "texts:", t[:10], flush=True)
    if any("إمكانية الوصول" in s for s in t):
        ok = tap_label(x, "المتابعة بدون الصلاحية") or tap_label(x, "متابعة")
        print("tapped dismiss:", ok, flush=True); time.sleep(6); continue
    if any("مواقيت" in s or "الفجر" in s for s in t):
        break
    sh("adb shell input keyevent 4"); time.sleep(3)
x=dump("final"); print("final texts:", texts(x)[:14], flush=True)
sh("adb exec-out screencap -p > out/card.png")
print("stored city now:", city(), flush=True)
print("KAMI_CITY:", sh("adb logcat -d | grep -i kami_city | tail -4").strip(), flush=True)
