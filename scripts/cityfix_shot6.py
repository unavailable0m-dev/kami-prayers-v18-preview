import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
PP=DIR+"/prayer_times_prefs.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1"))
    return m.group(1) if m else None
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
def clear_dialogs(x,tag):
    t=[n[0] for n in nodes(x)]
    if any(("isn't responding" in s) or ("not responding" in s) for s in t): tap(x,"Wait"); time.sleep(3); return True
    if any("keeps stopping" in s for s in t):
        print("   CRASH DIALOG",flush=True); sh(f"adb exec-out screencap -p > {OUT}/{tag}_crash.png")
        print("   crashbuf:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -8").strip(),flush=True)
        tap(x,"App info"); time.sleep(3); sh("adb shell input keyevent 4"); return True
    if any("إمكانية الوصول" in s for s in t): tap(x,"المتابعة بدون الصلاحية"); time.sleep(4); return True
    return False
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
sh(f"adb shell rm -f {PP}"); sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
# --- setup: city, method, confirm ---
city_done=False; method_done=False
for step in range(14):
    time.sleep(5)
    x=dump(f"u{step}"); t=[n[0] for n in nodes(x)]
    print(step,t[:12],flush=True)
    if clear_dialogs(x,"setup"): continue
    if any(("الفجر" in s) or ("الظهر" in s) for s in t):
        print("   CARD REACHED",flush=True); break
    if any("اختار المدينة" in s for s in t):
        tap(x,"Cairo, Egypt"); time.sleep(4); city_done=True; continue
    if any("اختار طريقة الحساب" in s for s in t) or any("طريقة الحساب" in s and "اختار" in s for s in t):
        for cand in ("Egyptian","مصر","الهيئة المصرية","Egypt"):
            if tap(x,cand,True): method_done=True; break
        time.sleep(4); continue
    if any("تأكيد وفتح التطبيق" in s for s in t) and city_done and method_done:
        tap(x,"تأكيد وفتح التطبيق",True); time.sleep(10); continue
    if any("اختيار طريقة الحساب" in s for s in t) and not method_done:
        tap(x,"اختيار طريقة الحساب",True); time.sleep(4); continue
    if any("اختيار المدينة" in s for s in t) and not city_done:
        tap(x,"اختيار المدينة",True); time.sleep(4); continue
print("city_done",city_done,"method_done",method_done,flush=True)
print("after setup city:",city(),flush=True)
print("prefs keys:", sh(f"adb shell cat {PP} 2>/dev/null | grep -o 'name=\"[^\"]*\" value=\"[^\"]*\"\\|name=\"[^\"]*\"' | tr '\\n' ' '").strip()[:600],flush=True)
x=dump("base"); print("BASE texts:",[n[0] for n in nodes(x) if n[0]][:14],flush=True)
sh(f"adb exec-out screencap -p > {OUT}/A.png")
print("BASE CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -6").strip(),flush=True)
# --- overwrite only the city, relaunch ---
sh(f"adb shell \"sed -i 's|name=\\\"key_city_name\\\">[^<]*<|name=\\\"key_city_name\\\">'+'{BAD}'+'<|' {PP}\"")
print("after sed city:",city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
for i in range(8):
    time.sleep(5)
    x=dump(f"b{i}")
    if clear_dialogs(x,"B"): continue
    t=[n[0] for n in nodes(x) if n[0]]
    print("B",i,t[:12],flush=True)
    if any(("الفجر" in s) or ("الظهر" in s) or ("القاهرة" in s) or ("المنصورة" in s) for s in t): break
sh(f"adb exec-out screencap -p > {OUT}/B.png")
print("B stored city:",city(),flush=True)
print("B KAMI_CITY:",sh("adb logcat -d | grep -i kami_city | tail -4").strip(),flush=True)
print("B CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Caused by' | head -8").strip(),flush=True)
