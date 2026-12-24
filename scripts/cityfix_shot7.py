import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"; PP=DIR+"/prayer_times_prefs.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1")); return m.group(1) if m else None
def nodes(x):
    out=[]
    for tag in re.findall(r'<node [^>]*?/?>', x):
        t=re.search(r'text="([^"]*)"', tag); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', tag)
        if t and b:
            a1,b1,a2,b2=map(int,b.groups()); out.append((t.group(1),(a1+a2)//2,(b1+b2)//2))
    return out
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def tap(x,label,contains=False):
    for t,cx,cy in nodes(x):
        if (label in t) if contains else (t==label):
            sh(f"adb shell input tap {cx} {cy}"); print(f"   tap {t!r}",flush=True); return True
    return False
def write_prefs(cityval):
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
         "    <int name=\"key_calc_method\" value=\"1\" />\n"
         "    <string name=\"key_city_name\">"+cityval+"</string>\n</map>\n")
    open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh(f"adb shell mkdir -p {DIR}"); sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
    sh(f"adb shell chown $(adb shell stat -c '%u:%g' /data/user/0/com.kami.prayers 2>/dev/null) {PP}")
    sh(f"adb shell chmod 660 {PP}")
    print("   prefs:",sh(f"adb shell cat {PP}").replace('\n',' ')[:200],flush=True)
def look(tag,secs=8):
    x=None
    for i in range(secs):
        time.sleep(5); x=dump(f"{tag}{i}"); t=[n[0] for n in nodes(x) if n[0]]
        print(f"{tag}[{i}]",t[:8],flush=True)
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            tap(x,"Wait"); continue
        if any("keeps stopping" in s for s in t):
            print("   CRASH DIALOG",flush=True); sh(f"adb exec-out screencap -p > {OUT}/{tag}_crash.png")
            print("   crashbuf:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -6").strip(),flush=True)
            tap(x,"App info"); time.sleep(2); sh("adb shell input keyevent 4"); continue
        if any("إمكانية الوصول" in s for s in t): tap(x,"المتابعة بدون الصلاحية"); time.sleep(4); continue
        if any(("الفجر" in s) or ("الظهر" in s) or ("العشاء" in s) for s in t): print("   CARD VISIBLE",flush=True); break
    return x
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(6)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
# baseline: a real city name
write_prefs("Cairo, Egypt")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=look("A"); sh(f"adb exec-out screencap -p > {OUT}/A.png")
print("A stored city:",city(),flush=True)
print("A CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -6").strip(),flush=True)
# coordinate string: the repair should replace it
write_prefs(BAD)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=look("B"); sh(f"adb exec-out screencap -p > {OUT}/B.png")
print("B stored city:",city(),flush=True)
print("B KAMI_CITY:",sh("adb logcat -d | grep -i kami_city | tail -4").strip(),flush=True)
print("B CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -6").strip(),flush=True)
