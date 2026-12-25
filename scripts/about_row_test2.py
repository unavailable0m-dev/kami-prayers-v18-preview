import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"; PP=DIR+"/prayer_times_prefs.xml"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def nodes(x):
    out=[]
    for tag in re.findall(r'<node [^>]*?/?>', x):
        t=re.search(r'text="([^"]*)"', tag); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', tag)
        if t and b:
            a1,b1,a2,b2=map(int,b.groups()); out.append((t.group(1),(a1+a2)//2,(b1+b2)//2,a1,b1,a2,b2))
    return out
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1"%tag)
    p='out/ui_%s.xml'%tag
    return open(p,encoding='utf-8',errors='replace').read() if os.path.exists(p) else ''
def tap_xy(x,y): sh(f"adb shell input tap {x} {y}")
def tap_label(x,label,contains=False):
    for t,cx,cy,*_ in nodes(x):
        if (label in t) if contains else (t==label):
            tap_xy(cx,cy); print(f"   tap {t!r} @{cx},{cy}",flush=True); return True
    return False
def dismiss(x,tag=""):
    t=[n[0] for n in nodes(x)]
    if any(("isn't responding" in s) or ("not responding" in s) for s in t):
        print(f"   ANR dialog {tag}",flush=True); tap_label(x,"Wait"); time.sleep(4); return True
    if any("keeps stopping" in s for s in t):
        print(f"   CRASH dialog {tag}",flush=True); tap_label(x,"App info"); time.sleep(2); sh("adb shell input keyevent 4"); return True
    if any("إمكانية الوصول" in s for s in t):
        tap_label(x,"المتابعة بدون الصلاحية"); time.sleep(4); return True
    return False
def wait_for(pred, tag, tries=14):
    for i in range(tries):
        time.sleep(6)
        x=dump(f"{tag}{i}")
        if dismiss(x,f"{tag}{i}"): continue
        t=[n[0] for n in nodes(x) if n[0]]
        print(f"{tag}[{i}]",t[:8],flush=True)
        if pred(t): return x, t
    return None, []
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
def drive_setup(x):
    """fallback: finish the app's own setup so the card shows"""
    t=[n[0] for n in nodes(x)]
    if any("اختيار المدينة" in s for s in t): tap_label(x,"اختيار المدينة",True); time.sleep(5); x=dump("st1")
    if any("Cairo, Egypt" in s for s in [n[0] for n in nodes(x)]): tap_label(x,"Cairo, Egypt"); time.sleep(5); x=dump("st2")
    if any("اختيار طريقة الحساب" in s for s in [n[0] for n in nodes(x)]): tap_label(x,"اختيار طريقة الحساب",True); time.sleep(5); x=dump("st3")
    for cand in ("Egyptian","مصر","الهيئة المصرية"):
        if tap_label(x,cand,True): time.sleep(5); x=dump("st4"); break
    if any("تأكيد وفتح التطبيق" in s for s in [n[0] for n in nodes(x)]):
        tap_label(x,"تأكيد وفتح التطبيق",True); time.sleep(10)
    return x

def top(): return sh("adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity'").strip()
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(20)
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3)
write_prefs("Cairo, Egypt")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2); sh("adb logcat -c")
def launch():
    out=sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 2>&1 | tail -2")
    print("launch:",out.strip()[:120],flush=True)
def ensure_card(tag):
    for attempt in range(3):
        launch(); time.sleep(10)
        x,t = wait_for(lambda t: any(("الفجر" in s) or ("الظهر" in s) for s in t), f"{tag}{attempt}", tries=8)
        if x is not None:
            return x,t
        if t and any("اختيار المدينة" in s or "خلّينا نضبط" in s for s in t):
            drive_setup(x)
            x,t = wait_for(lambda t: any(("الفجر" in s) or ("الظهر" in s) for s in t), f"{tag}S{attempt}", tries=6)
            if x is not None: return x,t
    return None,[]
x,t = ensure_card("card")
if x is None:
    print("retry launch",flush=True)
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(4)
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    x,t = wait_for(lambda t: any(("الفجر" in s) or ("الظهر" in s) for s in t), "card2")
if x is None: print("RESULT: NO_CARD",flush=True); raise SystemExit
# settings
tap_label(x,"الإعدادات")
x,t = wait_for(lambda t: any(("عن التطبيق" in s) for s in t), "settings")
if x is None: print("RESULT: NO_SETTINGS",flush=True); raise SystemExit
tap_label(x,"عن التطبيق",True)
x,t = wait_for(lambda t: any(("التحقق من وجود تحديث" in s) for s in t), "about")
sh("adb exec-out screencap -p > out/about.png")
if x is None:
    print("CRASHBUF:", sh("adb logcat -d -b crash | tail -40").strip()[:2500],flush=True)
    print("MAINBUF:", sh("adb logcat -d | grep -iE 'FATAL EXCEPTION' -A8 | tail -25").strip()[:1500],flush=True)
    print("KAMI:", sh("adb logcat -d | grep -i KAMI_UPD | tail -8").strip()[:800],flush=True)
    print("RESULT: NO_ROW",flush=True); raise SystemExit
row=[n for n in nodes(x) if "التحقق من وجود تحديث" in n[0]][0]
print("ROW:",row,flush=True)
_,cx,cy,a1,b1,a2,b2 = row
tops=[]
for (lx,ly,tag) in ((cx,cy,"center"),(a2-40,cy,"right"),(a1+40,cy,"left")):
    tap_xy(lx,ly); time.sleep(6)
    t1=top(); print(f"top after {tag} tap:",t1,flush=True)
    print("KAMI_UPD:",sh("adb logcat -d | grep -i 'KAMI_UPD' | tail -4").strip(),flush=True)
    print("FATAL:",sh("adb logcat -d | grep -A3 'FATAL EXCEPTION' | tail -6").strip()[:400],flush=True)
    tops.append(t1)
    if "UpdateActivity" in t1: break
top1 = tops[-1]
print("KAMI_UPD:",sh("adb logcat -d | grep -i 'KAMI_UPD' | tail -3").strip(),flush=True)
sh("adb exec-out screencap -p > out/after_row_tap.png")
hit1 = "UpdateActivity" in top1
sh("adb shell input keyevent 4"); time.sleep(3)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3); sh("adb logcat -c")
x,t = ensure_card("prayer2")
if x is None: print("RESULT: NO_CARD2 hit1=",hit1,flush=True); raise SystemExit
tap_xy(cx,cy); time.sleep(7)
top2=top(); print("top after stray tap:",top2,flush=True)
print("KAMI_UPD stray:",sh("adb logcat -d | grep -i 'KAMI_UPD' | tail -3").strip(),flush=True)
sh("adb exec-out screencap -p > out/stray_tap.png")
hit2 = "UpdateActivity" in top2
print("RESULT:", "PASS" if (hit1 and not hit2) else "FAIL", "row_tap_opened=",hit1,"stray_opened=",hit2,flush=True)
