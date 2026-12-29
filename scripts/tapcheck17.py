# Place the 4x1 prayer-pill widget on the launcher and capture it, then compare with the in-app row.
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
def tapxy(x,y,w=3):
    sh("adb shell input tap %d %d"%(x,y)); time.sleep(w)
def shot(n):
    sh("adb exec-out screencap -p > %s/%s.png"%(OUT,n)); return os.path.getsize("%s/%s.png"%(OUT,n))
def find_cell(ns):
    """The tracker widget cell in the picker: label متتبع الصلوات, 4 wide by 1 high."""
    for n in ns:
        hay=(n["desc"] or "")+" "+(n["text"] or "")
        if "متتبع" in hay or "4 wide by 1" in hay or "4 × 1" in hay:
            return n
    return None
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
sh("adb shell settings put global hide_error_dialogs 0")
note(sh("adb install -r -g test/app3.apk").strip()[-70:])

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
        if find(ns,"اختار المدينة"):
            d=find(ns,"تأكيد المدينة المحفوظة")
            if d: tap(d); note("city dialog"); continue
        if find(ns,"اختار طريقة الحساب"):
            d=find(ns,"Umm Al-Qura")
            if d: tap(d); note("method dialog"); continue
        hdr=find(ns,"خلّينا نضبط المواقيت")
        if hdr:
            n=find(ns,"Umm Al-Qura") or find(ns,"تأكيد المدينة المحفوظة")
            if n: tap(n); note("dialog %s"%(n["desc"] or n["text"])[:26]); continue
            if find(ns,"لسه مختارتش المدينة"):
                n=find(ns,"اختيار المدينة")
                if n: tap(n); note("city picker"); continue
            if find(ns,"لسه مختارتش طريقة الحساب"):
                n=find(ns,"اختيار طريقة الحساب")
                if n: tap(n); note("method picker"); continue
            c=[x for x in ns if x["clk"] and x["y1"]>1200]
            if c:
                b=max(c,key=lambda x:x["y2"]); tap(b,6); note("confirm %d,%d"%(b["cx"],b["cy"])); continue
        sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(6)
    return False

seed()
note("ready: %s"%ensure_ready("r"))
xml=dump("app"); summ("app",xml); shot("a_app")

# ---- launcher: fresh, then long-press empty area -> Widgets -> the app -> its widget list
def open_widget_list(tag):
    sh("adb shell am force-stop com.google.android.apps.nexuslauncher"); time.sleep(2)
    sh("adb shell input keyevent 3"); time.sleep(8)
    sh("adb shell input swipe 540 1150 540 1150 1200"); time.sleep(4)
    xml=dump(tag+"_m"); ns=nodes(xml)
    note("%s menu: %s"%(tag,"; ".join((x["desc"] or x["text"])[:16] for x in ns if (x["text"] or x["desc"]))[:140]))
    w=find(ns,"Widgets","الودجات","ودجات")
    if w: tap(w,5)
    else:
        sh("adb shell input keyevent 4"); time.sleep(2)
    xml=dump(tag+"_p"); ns=nodes(xml); shot(tag+"_picker")
    note("%s picker: %d nodes"%(tag,len(ns)))
    # the picker starts on the system apps; the app entry is further down
    app=None
    for i in range(9):
        ns=nodes(xml)
        app=find(ns,"سراج","Kami")
        if app: break
        sh("adb shell input swipe 540 1900 540 900 400"); time.sleep(2)
        xml=dump(tag+"_pp%d"%i); summ(tag+"_pp%d"%i,xml); shot(tag+"_pp%d"%i)
        note("%s picker scroll %d: %s"%(tag,i,"; ".join((x["desc"] or x["text"])[:18] for x in nodes(xml) if (x["text"] or x["desc"]))[:150]))
    if app:
        note("%s app entry %s at %d,%d"%(tag,(app["desc"] or app["text"])[:16],app["cx"],app["cy"]))
        tap(app,5)
    else:
        note("%s app entry not found"%tag)
    xml=dump(tag+"_a"); summ(tag+"_a",xml); shot(tag+"_app")
    note("%s list: %s"%(tag,"; ".join((x["desc"] or x["text"])[:22] for x in nodes(xml) if (x["text"] or x["desc"]))[:220]))
    for i in range(8):
        c=find_cell(nodes(xml))
        if c: return c,xml
        sh("adb shell input swipe 540 1750 540 800 350"); time.sleep(2)
        xml=dump(tag+"_s%d"%i); summ(tag+"_s%d"%i,xml); shot(tag+"_s%d"%i)
    return None,xml

def home_shot(tag):
    sh("adb shell input keyevent 3"); time.sleep(4)
    xml=dump(tag); ns=summ(tag,xml); shot(tag)
    names=[x for x in ns if x["text"] in ("الفجر","الظهر","العصر","المغرب","العشاء")]
    return names,xml

placed=False
cell,xml = open_widget_list("w1")
if cell:
    note("cell: %s box [%d,%d][%d,%d]"%((cell["desc"] or cell["text"])[:40],cell["x1"],cell["y1"],cell["x2"],cell["y2"]))
    tap(cell,6)
    note("focus after tap: %s"%focus().replace("\n"," | ")[:120])
    names,xml=home_shot("h_tap"); placed=len(names)>0
    note("placed after tap: %s (%d names)"%(placed,len(names)))
else:
    note("tracker cell not found in the app's widget list")

if not placed:
    cell,_=open_widget_list("w2")
    if cell:
        note("draganddrop from %d,%d"%(cell["cx"],cell["cy"]))
        sh("adb shell input draganddrop %d %d %d %d 1600"%(cell["cx"],cell["cy"],540,900)); time.sleep(6)
        note("focus after drag: %s"%focus().replace("\n"," | ")[:120])
        names,xml=home_shot("h_drag"); placed=len(names)>0
        note("placed after drag: %s (%d names)"%(placed,len(names)))

if not placed:
    cell,_=open_widget_list("w3")
    if cell:
        x1,y1,x2,y2=cell["cx"],cell["cy"],540,900
        note("motionevent drag from %d,%d"%(x1,y1))
        sh("adb shell input motionevent DOWN %d %d"%(x1,y1)); time.sleep(1.2)
        for i in range(1,9):
            sh("adb shell input motionevent MOVE %d %d"%(x1+(x2-x1)*i//8, y1+(y2-y1)*i//8)); time.sleep(0.15)
        time.sleep(0.5)
        sh("adb shell input motionevent UP %d %d"%(x2,y2)); time.sleep(6)
        note("focus after move-drag: %s"%focus().replace("\n"," | ")[:120])
        names,xml=home_shot("h_move"); placed=len(names)>0
        note("placed after move-drag: %s (%d names)"%(placed,len(names)))

note("FINAL placed: %s"%placed)
note("appwidgets: %s"%sh("adb shell dumpsys appwidget | grep -iE 'com.kami|appWidgetId' | head -24").replace("\n"," | ")[:500])
# the in-app row for the sync comparison
sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(10)
xml=dump("inapp"); summ("inapp",xml); shot("inapp")
for k in range(3):
    sh("adb shell input swipe 540 1600 540 900 300"); time.sleep(2)
xml=dump("inapp2"); summ("inapp2",xml); shot("inapp2")
open("%s/log.txt"%OUT,"w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime|AppWidget|RemoteViews|kami' | tail -120"))
open("%s/crash.txt"%OUT,"w").write(sh("adb logcat -d -b crash"))
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
print("DONE")
