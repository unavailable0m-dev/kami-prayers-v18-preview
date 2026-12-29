# Open the Qibla panel by tapping the Kaaba button and capture the crash trace.
import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PKG="com.kami.prayers"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/ui.xml %s/ui_%s.xml >/dev/null 2>&1" % (OUT, tag))
    p="%s/ui_%s.xml" % (OUT, tag)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups())
        t=re.search(r'\btext="([^"]*)"', s); d=re.search(r'content-desc="([^"]*)"', s)
        c=re.search(r'class="([^"]*)"', s); k=re.search(r'clickable="([^"]*)"', s)
        out.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,cx=(x1+x2)//2,cy=(y1+y2)//2,
                        text=(t.group(1) if t else ""),desc=(d.group(1) if d else ""),
                        cls=(c.group(1) if c else ""),clk=(k.group(1)=="true" if k else False)))
    return out
def find(ns,*words):
    for n in ns:
        hay=(n["desc"] or "")+" "+(n["text"] or "")
        if any(w in hay for w in words): return n
    return None
def tap(n,w=3):
    sh("adb shell input tap %d %d"%(n["cx"],n["cy"])); time.sleep(w)
def shot(n):
    sh("adb exec-out screencap -p > %s/%s.png"%(OUT,n)); return os.path.getsize("%s/%s.png"%(OUT,n))
def focus(): return sh("adb shell dumpsys window | grep -E 'mCurrentFocus' | head -2").strip()
def summ(name,xml):
    ns=nodes(xml)
    with open("%s/%s.nodes.txt"%(OUT,name),"w",encoding="utf-8") as f:
        for n in ns:
            if n["text"] or n["desc"] or n["clk"]:
                f.write("%-4s [%4d,%4d][%4d,%4d] %-44s %s\n"%("CLK" if n["clk"] else "-",n["x1"],n["y1"],n["x2"],n["y2"],(n["desc"] or n["text"])[:44],n["cls"].split(".")[-1]))
    return ns
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
note("boot completed")
sh("adb shell settings put global hide_error_dialogs 1")
# a fresh boot sometimes lands on a system app's first-run screen that steals focus
sh("adb shell pm disable-user --user 0 com.google.android.calendar >/dev/null 2>&1")
sh("adb shell pm disable-user --user 0 com.google.android.apps.docs >/dev/null 2>&1")
sh("adb shell input keyevent 4"); time.sleep(2)
note(sh("adb install -r -g test/app3.apk").strip()[-70:])
note("sensors: %s"%sh("adb shell dumpsys sensorservice | grep -iE '^[0-9]+\)|Sensor List' | head -12").replace("\n"," | ")[:300])

def seed():
    """Write the setup answer straight into the app's prefs so the wizard does not block the tap."""
    DIR="/data/user/0/com.kami.prayers/shared_prefs"
    open('/tmp/pw.xml','w',encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Mecca, Saudi Arabia</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p "+DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/prayer_times_prefs.xml" % DIR)
    sh("adb shell chmod 660 %s/prayer_times_prefs.xml" % DIR)
    open('/tmp/gw.xml','w',encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh('adb shell "cp /sdcard/gw.xml %s/kami_glass_access_setup.xml"' % DIR)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/kami_glass_access_setup.xml" % DIR)
    sh("adb shell chmod 660 %s/kami_glass_access_setup.xml" % DIR)
    note("prefs seeded")

def main_screen(xml):
    ns=nodes(xml)
    return (find(ns,"مواقيت الصلاة") is not None) and (find(ns,"خلّينا نضبط المواقيت") is None)
def clear_sys(ns):
    if find(ns,"isn't responding") or find(ns,"يستجيب"):
        w=find(ns,"Wait","انتظار")
        if w: tap(w); return True
    c=find(ns,"المتابعة بدون الصلاحية")
    if c: tap(c); return True
    return False
def ensure_ready(tag):
    sh("adb shell am force-stop "+PKG); time.sleep(2)
    sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(14)
    for i in range(24):
        xml=dump("%s_%d"%(tag,i)); ns=nodes(xml)
        if clear_sys(ns): continue
        if main_screen(xml): return True
        # a picker dialog hides the wizard header, so answer it first
        d=find(ns,"تأكيد المدينة المحفوظة") or find(ns,"Umm Al-Qura")
        if d and find(ns,"اختار المدينة") is None and find(ns,"اختار طريقة الحساب") is None:
            tap(d); note("dialog %s"%((d["desc"] or d["text"])[:26])); continue
        if find(ns,"اختار المدينة"):
            d=find(ns,"تأكيد المدينة المحفوظة")
            if d: tap(d); note("city dialog"); continue
        if find(ns,"اختار طريقة الحساب"):
            d=find(ns,"Umm Al-Qura")
            if d: tap(d); note("method dialog"); continue
        if find(ns,"خلّينا نضبط المواقيت"):
            n=find(ns,"Umm Al-Qura") or find(ns,"تأكيد المدينة المحفوظة")
            if n: tap(n); continue
            if find(ns,"لسه مختارتش المدينة"):
                n=find(ns,"اختيار المدينة")
                if n: tap(n); continue
            if find(ns,"لسه مختارتش طريقة الحساب"):
                n=find(ns,"اختيار طريقة الحساب")
                if n: tap(n); continue
            c=[x for x in ns if x["clk"] and x["y1"]>1200]
            if c:
                b=max(c,key=lambda x:x["y2"]); tap(b,6); continue
        sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(6)
    return False

seed()
note("ready: %s"%ensure_ready("r"))
open("%s/launch_crash.txt"%OUT,"w").write(sh("adb logcat -d -b crash"))
open("%s/launch_log.txt"%OUT,"w").write(sh("adb logcat -d | grep -iE 'kami|FATAL|AndroidRuntime' | tail -120"))
# clear anything the slow emulator threw up before the real capture
for i in range(4):
    xml=dump("pre%d"%i); ns=nodes(xml)
    if find(ns,"isn't responding") or find(ns,"يستجيب"):
        w=find(ns,"Wait","انتظار")
        if w: tap(w); continue
    break
sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(6)
xml=dump("app"); ns=summ("app",xml); shot("a_app")
note("app screen: %s"%"; ".join((x["desc"] or x["text"])[:24] for x in ns if (x["text"] or x["desc"]))[:300])
btn=find(ns,"القبلة")
if btn:
    note("kaaba node [%d,%d][%d,%d] %dx%d"%(btn["x1"],btn["y1"],btn["x2"],btn["y2"],btn["x2"]-btn["x1"],btn["y2"]-btn["y1"]))
else:
    note("kaaba node not found; falling back to 975,244")
    sh("adb shell input tap 975 244")

note("pid before: %s"%sh("adb shell pidof com.kami.prayers").strip())
sh("adb logcat -c"); time.sleep(1)
if btn: tap(btn,1)
else: sh("adb shell input tap 975 244")
for i in range(6):
    time.sleep(2)
    f=focus(); note("t+%ds focus: %s"%(2*(i+1), f.replace("\n"," | ")[:130]))
    xml=dump("q%d"%i); ns=summ("q%d"%i,xml); shot("q%d"%i)
    if find(ns,"keeps stopping","يتوقف") or find(ns,"Close app"):
        note("CRASH DIALOG: %s"%"; ".join((x["text"] or x["desc"])[:40] for x in ns if (x["text"] or x["desc"]))[:240])
        break
    if find(ns,"القبلة","قبلة","Qibla") and not find(ns,"مواقيت الصلاة"):
        note("qibla screen nodes: %s"%"; ".join((x["text"] or x["desc"])[:26] for x in ns if (x["text"] or x["desc"]))[:300])
        break
note("pid after: %s"%sh("adb shell pidof com.kami.prayers").strip())
open("%s/crash.txt"%OUT,"w").write(sh("adb logcat -d -b crash"))
open("%s/log_qibla.txt"%OUT,"w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime|Exception|qibla|Qibla|Sensor|sensor' | tail -200"))
open("%s/log_full.txt"%OUT,"w").write(sh("adb logcat -d | tail -400"))
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
print("DONE")
