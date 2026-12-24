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
def tap(x,label):
    for t,cx,cy in nodes(x):
        if t==label: sh(f"adb shell input tap {cx} {cy}"); return True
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
def stop(): sh("adb shell am force-stop com.kami.prayers"); time.sleep(4)
def crash(tag):
    out=sh("adb logcat -d | grep -A20 'FATAL EXCEPTION' | head -30")
    print(f"{tag} CRASH TRACE:",out.strip()[:1500],flush=True)
def look(tag,secs=9):
    x=None
    for i in range(secs):
        time.sleep(5); x=dump(f"{tag}{i}"); t=[n[0] for n in nodes(x) if n[0]]
        print(f"{tag}[{i}]",t[:6],flush=True)
        if any(("isn't responding" in s) or ("not responding" in s) for s in t): tap(x,"Wait"); continue
        if any("keeps stopping" in s for s in t):
            print("   CRASH DIALOG",flush=True); crash(tag); tap(x,"App info"); time.sleep(2); sh("adb shell input keyevent 4"); continue
        if any("إمكانية الوصول" in s for s in t): tap(x,"المتابعة بدون الصلاحية"); time.sleep(4); continue
        if any(("الفجر" in s) or ("الظهر" in s) for s in t):
            print("   CARD VISIBLE",flush=True); time.sleep(3); x=dump(f"{tag}final"); break
    return x
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(6)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
# A: clean city
stop(); write_prefs("Cairo, Egypt"); sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=look("A"); sh(f"adb exec-out screencap -p > {OUT}/A.png"); print("A stored:",city(),flush=True)
# B: coordinate write, app stopped first so nothing flushes over it
stop(); write_prefs(BAD); print("B pre-write city:",city(),flush=True); sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(30)
print("B stored after launch:",city(),flush=True)
print("B KAMI_CITY:",sh("adb logcat -d | grep -i kami_city | tail -5").strip()[:800],flush=True)
crash("B"); sh(f"adb exec-out screencap -p > {OUT}/B.png")
# C: relaunch on the repaired file, card should read the city
stop(); print("C pre-launch city:",city(),flush=True); sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=look("C"); sh(f"adb exec-out screencap -p > {OUT}/C.png")
print("C texts:",[n[0] for n in nodes(x) if n[0]][:8],flush=True)
print("C stored:",city(),flush=True); crash("C")
