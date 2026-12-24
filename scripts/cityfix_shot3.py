import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
PP=DIR+"/prayer_times_prefs.xml"; REF=DIR+"/kami_widget_glass.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1"))
    return m.group(1) if m else None
def write_prefs(label):
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
         "    <string name=\"key_city_name\">"+label+"</string>\n"
         "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
    open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh(f"adb shell mkdir -p {DIR}")
    sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
    owner=sh(f"adb shell stat -c '%u:%g' {REF} 2>/dev/null").strip()
    ctx=sh(f"adb shell ls -Z {REF} 2>/dev/null").split()
    if owner: sh(f"adb shell chown {owner} {PP}")
    sh(f"adb shell chmod 660 {PP}")
    if ctx: sh(f"adb shell chcon {ctx[0]} {PP} 2>/dev/null || true")
    print("   wrote:", sh(f"adb shell ls -lZ {PP} 2>&1").strip()[:160],flush=True)
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def tap_label(x,label):
    for m in re.finditer(r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x):
        a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); return True
    return False
def launch(tag):
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c")
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    for i in range(12):
        time.sleep(6)
        x=dump(f"{tag}{i}"); t=re.findall(r'text="([^"]+)"',x)
        print(f"{tag}[{i}]", t[:6],flush=True)
        if any("isn't responding" in s or "not responding" in s for s in t):
            tap_label(x,"Wait"); print("   anr->wait",flush=True); continue
        if any("إمكانية الوصول" in s for s in t):
            tap_label(x,"المتابعة بدون الصلاحية"); print("   glass dismissed",flush=True); time.sleep(4); continue
        if any(("الفجر" in s) or ("مواقيت" in s) or ("الظهر" in s) for s in t):
            print("   card visible",flush=True); break
        sh("adb shell am start -n com.kami.prayers/com.example.MainActivity >/dev/null 2>&1")
    sh(f"adb exec-out screencap -p > {OUT}/{tag}.png")
    print(f"{tag} stored city:", city(),flush=True)
    print(f"{tag} KAMI_CITY:", sh("adb logcat -d | grep -i kami_city | tail -3").strip(),flush=True)

sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1"); time.sleep(12)
x=dump("boot"); t=re.findall(r'text="([^"]+)"',x); print("first texts:",t[:6],flush=True)
if any("إمكانية الوصول" in s for s in t): tap_label(x,"المتابعة بدون الصلاحية"); time.sleep(5)
write_prefs("Cairo, Egypt")
launch("A")
write_prefs(BAD)
launch("B")
print("DONE stored:", city(),flush=True)
