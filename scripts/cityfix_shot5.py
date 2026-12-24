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
def settle(tag,stop=("الفجر","الظهر","مواقيت","اختار المدينة","خلّينا"),maxit=10):
    for i in range(maxit):
        time.sleep(5)
        x=dump(f"{tag}{i}"); t=[n[0] for n in nodes(x)]
        print(f"{tag}[{i}]",t[:6],flush=True)
        if any(("isn't responding" in s) or ("not responding" in s) for s in t): tap(x,"Wait"); continue
        if any("keeps stopping" in s for s in t):
            print("   CRASH DIALOG",flush=True); sh(f"adb exec-out screencap -p > {OUT}/{tag}_crash.png")
            print("   crashbuf:",sh("adb logcat -d -b crash | tail -20").strip(),flush=True)
            tap(x,"App info"); time.sleep(3); sh("adb shell input keyevent 4"); continue
        if any("إمكانية الوصول" in s for s in t): tap(x,"المتابعة بدون الصلاحية"); time.sleep(4); continue
        break
    return x
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
# ---------- 1. reproduce the crash from a synthetic 3-key prefs file ----------
sh(f"adb shell mkdir -p {DIR}")
xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
     "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
     "    <string name=\"key_city_name\">"+BAD+"</string>\n"
     "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
sh(f"adb shell chown $(adb shell stat -c '%u:%g' /data/user/0/com.kami.prayers 2>/dev/null) {PP}")
sh(f"adb shell chmod 660 {PP}")
sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(20)
print("SYNTH stored city:",city(),flush=True)
print("SYNTH CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Exception|at com.kami' | head -25").strip(),flush=True)
print("SYNTH KAMI_CITY:",sh("adb logcat -d | grep -i kami_city | tail -3").strip(),flush=True)
sh(f"adb exec-out screencap -p > {OUT}/synth.png")
# ---------- 2. real setup through the UI ----------
sh(f"adb shell rm -f {PP}"); sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=settle("s")
for step in range(8):
    t=[n[0] for n in nodes(x)]
    print("setup:",t[:12],flush=True)
    if any("اختار المدينة" in s for s in t):
        if tap(x,"Cairo, Egypt"): time.sleep(5); x=dump(f"c{step}"); continue
    if any("اختيار المدينة" in s for s in t):
        tap(x,"اختيار المدينة",True); time.sleep(4); x=dump(f"p{step}"); continue
    if any("اختيار طريقة الحساب" in s for s in t):
        tap(x,"اختيار طريقة الحساب",True); time.sleep(4); x=dump(f"m{step}"); continue
    if any("تأكيد وفتح التطبيق" in s for s in t):
        tap(x,"تأكيد وفتح التطبيق",True); time.sleep(10); x=dump(f"f{step}"); break
    if any(("الفجر" in s) or ("الظهر" in s) for s in t): break
    time.sleep(3); x=dump(f"z{step}")
print("after setup city:",city(),flush=True)
print("prefs keys:", sh(f"adb shell cat {PP} 2>/dev/null | grep -o 'name=\"[^\"]*\"' | tr '\\n' ' '").strip()[:500],flush=True)
print("BASE texts:",[n[0] for n in nodes(x)][:14],flush=True)
sh(f"adb exec-out screencap -p > {OUT}/A.png")
# ---------- 3. overwrite only the city, relaunch ----------
if os.path.exists('/tmp/none'): pass
sh(f"adb shell \"sed -i 's|name=\\\"key_city_name\\\">[^<]*<|name=\\\"key_city_name\\\">'+'{BAD}'+'<|' {PP}\"")
print("after sed city:",city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c; adb logcat -b crash -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
x=settle("B")
print("B texts:",[n[0] for n in nodes(x)][:14],flush=True)
sh(f"adb exec-out screencap -p > {OUT}/B.png")
print("B stored city:",city(),flush=True)
print("B KAMI_CITY:",sh("adb logcat -d | grep -i kami_city | tail -4").strip(),flush=True)
print("B CRASHBUF:",sh("adb logcat -d -b crash | grep -E 'FATAL|Exception|at com.kami' | head -25").strip(),flush=True)
