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
def write_glass():
    PG=DIR+"/kami_glass_access_setup.xml"
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    open('/tmp/gw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh(f"adb shell \"cp /sdcard/gw.xml {PG}\"")
    sh(f"adb shell chown $(adb shell stat -c '%u:%g' /data/user/0/com.kami.prayers 2>/dev/null) {PG}")
    sh(f"adb shell chmod 660 {PG}")
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"',x)
def tap_text(x, needle):
    for m in re.finditer(r'<node [^>]*text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        t=m.group(1)
        if needle in t:
            a,b,c,d=map(int,m.groups()[1:]); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); print("tapped",t); return True
    return False
def dismiss(x):
    for label in ("Wait","المتابعة بدون صلاحية"):
        for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); time.sleep(2)
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(15)
write_prefs("Cairo, Egypt"); write_glass()
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
ok=False
for attempt in range(3):
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    for i in range(10):
        time.sleep(6); x=dump(f"n{attempt}_{i}")
        dismiss(x)
        t=texts(x)
        if any(("الفجر" in s) or ("الظهر" in s) or ("القبلة" in s) for s in t): ok=True; break
    if ok: break
open("out/base_ready.txt","w").write("READY %s\n"%ok)
x=dump("home")
open("out/base_home_texts.txt","w").write("\n".join(texts(x)))
sh("adb exec-out screencap -p > out/base_home.png")
got=False
for attempt in range(4):
    sh("adb shell input tap 738 2190"); time.sleep(9)
    x=dump("qibla%d"%attempt); dismiss(x)
    t=texts(x)
    open("out/base_qibla_texts_%d.txt"%attempt,"w").write("\n".join(t))
    sh("adb exec-out screencap -p > out/base_qibla_%d.png"%attempt)
    if any(("بوصلة" in s2) or ("اتجاه" in s2) or ("راوية" in s2) for s2 in t): got=True; break
open("out/base_done.txt","w").write("tapped_qibla %s\n"%got)
