import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PP="/data/user/0/com.kami.prayers/shared_prefs/prayer_times_prefs.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1"))
    return m.group(1) if m else None
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def tap_label(x,label,contains=False):
    pat = r'<node [^>]*text="[^"]*'+re.escape(label)+r'[^"]*"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' if contains else r'<node [^>]*text="'+re.escape(label)+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"'
    for m in re.finditer(pat,x):
        a,b,c,d=map(int,m.groups()); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); return True
    return False
def settle(tag,maxit=8):
    """dismiss ANR/crash dialogs and glass screen; return final texts"""
    t=[]
    for i in range(maxit):
        time.sleep(5)
        x=dump(f"{tag}{i}"); t=re.findall(r'text="([^"]+)"',x)
        print(f"{tag}[{i}]",t[:6],flush=True)
        if any(("isn't responding" in s) or ("not responding" in s) for s in t):
            tap_label(x,"Wait"); continue
        if any("keeps stopping" in s for s in t):
            print("   CRASH DIALOG",flush=True); sh(f"adb exec-out screencap -p > {OUT}/{tag}_crash.png")
            tap_label(x,"App info"); time.sleep(3); sh("adb shell input keyevent 4"); continue
        if any("إمكانية الوصول" in s for s in t):
            tap_label(x,"المتابعة بدون الصلاحية"); time.sleep(4); continue
        break
    return t
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1"); time.sleep(10)
t=settle("s")
# ---- complete setup through the real UI so the app writes its own prefs ----
for step in range(6):
    x=dump(f"setup{step}"); t=re.findall(r'text="([^"]+)"',x)
    print("setup texts:",t[:10],flush=True)
    if any("اختيار المدينة" in s for s in t):
        tap_label(x,"اختيار المدينة",contains=True); time.sleep(4); continue
    if any("القاهرة" in s for s in t):
        tap_label(x,"القاهرة",contains=True); time.sleep(4); continue
    if any("تأكيد وفتح التطبيق" in s for s in t):
        tap_label(x,"تأكيد وفتح التطبيق",contains=True); time.sleep(8); break
    if any(("الفجر" in s) or ("الظهر" in s) for s in t):
        break
    tap_label(x,"المتابعة",contains=True)
    time.sleep(3)
print("after setup city:",city(),flush=True)
print("prefs keys:", sh(f"adb shell cat {PP} 2>/dev/null | grep -o 'name=\"[^\"]*\"' | tr '\\n' ' '").strip()[:400],flush=True)
# baseline card
x=dump("base"); print("BASE texts:",re.findall(r'text="([^"]+)"',x)[:12],flush=True)
sh("adb exec-out screencap -p > out/A.png")
# ---- overwrite only the city with a coordinate string, keep the app's own file ----
sh(f"adb shell \"sed -i 's|name=\\\"key_city_name\\\">[^<]*<|name=\\\"key_city_name\\\">'+'{BAD}'+'<|' {PP}\"")
print("after sed city:",city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
t=settle("B")
x=dump("Bfinal"); print("B texts:",re.findall(r'text="([^"]+)"',x)[:14],flush=True)
sh("adb exec-out screencap -p > out/B.png")
print("B stored city:",city(),flush=True)
print("KAMI_CITY:", sh("adb logcat -d | grep -i kami_city | tail -4").strip(),flush=True)
print("CRASH BUF:", sh("adb logcat -d -b crash | tail -25").strip(),flush=True)
