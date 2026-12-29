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
    for i in range(14):
        xml=dump("%s_%d"%(tag,i)); ns=nodes(xml)
        if clear_sys(ns): continue
        if main_screen(xml): return True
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

note("ready: %s"%ensure_ready("r"))
xml=dump("app"); summ("app",xml); shot("a_app")

# ---- launcher: fresh, then long-press empty area -> Widgets
sh("adb shell am force-stop com.google.android.apps.nexuslauncher"); time.sleep(2)
sh("adb shell input keyevent 3"); time.sleep(8)
sh("adb shell input swipe 540 1150 540 1150 1200"); time.sleep(4)
xml=dump("h1"); ns=summ("h1",xml); shot("h1_menu")
note("menu: %s"%"; ".join((x["desc"] or x["text"])[:18] for x in ns if (x["text"] or x["desc"]))[:180])
w=find(ns,"Widgets","الودجات","ودجات")
if w: tap(w,5)
else:
    sh("adb shell input keyevent 4"); time.sleep(2)
xml=dump("h2"); ns=summ("h2",xml); shot("h2_picker")
note("picker: %d nodes"%len(ns))
# search the picker for the pill widget
s=[x for x in ns if x["cls"].endswith("EditText")]
if s:
    tap(s[0],2); sh("adb shell input text pill"); time.sleep(4)
    xml=dump("h2s"); ns=summ("h2s",xml); shot("h2_search")
    note("search: %s"%"; ".join((x["desc"] or x["text"])[:26] for x in ns if (x["text"] or x["desc"]))[:260])

cell=None
for i in range(5):
    ns=nodes(xml)
    cell=find(ns,"Prayer Pill","كبسولة الصلاة")
    if cell: break
    sh("adb shell input swipe 540 1700 540 800 350"); time.sleep(2)
    xml=dump("h3_%d"%i); summ("h3_%d"%i,xml); shot("h3_%d"%i)
if cell:
    note("cell: %s at %d,%d box [%d,%d][%d,%d]"%((cell["desc"] or cell["text"])[:40],cell["cx"],cell["cy"],cell["x1"],cell["y1"],cell["x2"],cell["y2"]))
else:
    note("pill widget not found in picker")

def widget_on_home(tag):
    sh("adb shell input keyevent 3"); time.sleep(3)
    xml=dump(tag); ns=nodes(xml)
    summ(tag,xml); shot(tag)
    names=[x for x in ns if x["text"] in ("الفجر","الظهر","العصر","المغرب","العشاء","الشروق")]
    return (names, xml)

placed=False
if cell:
    # 1) tap to add
    tap(cell,5)
    f=focus(); note("focus after tap: %s"%f.replace("\n"," | ")[:120])
    xml=dump("h4"); ns=summ("h4",xml); shot("h4_after_tap")
    note("after tap: %s"%"; ".join((x["desc"] or x["text"])[:20] for x in ns if (x["text"] or x["desc"]))[:200])
    names,xml=widget_on_home("h5")
    placed=len(names)>0
    note("placed after tap: %s"%placed)
    if not placed:
        # 2) drag-and-drop from the picker cell
        sh("adb shell input keyevent 3"); time.sleep(2)
        sh("adb shell input swipe 540 1150 540 1150 1200"); time.sleep(3)
        xml=dump("d1"); ns=nodes(xml)
        w=find(ns,"Widgets","الودجات")
        if w: tap(w,5)
        xml=dump("d2"); ns=nodes(xml)
        s=[x for x in ns if x["cls"].endswith("EditText")]
        if s:
            tap(s[0],2); sh("adb shell input text pill"); time.sleep(4)
            xml=dump("d3"); ns=nodes(xml)
        cell=find(ns,"Prayer Pill","كبسولة الصلاة")
        if cell:
            note("drag from %d,%d"%(cell["cx"],cell["cy"]))
            sh("adb shell input draganddrop %d %d %d %d 1600"%(cell["cx"],cell["cy"],540,900)); time.sleep(6)
            f=focus(); note("focus after drag: %s"%f.replace("\n"," | ")[:120])
            xml=dump("d4"); ns=summ("d4",xml); shot("d4_after_drag")
            note("after drag: %s"%"; ".join((x["desc"] or x["text"])[:20] for x in ns if (x["text"] or x["desc"]))[:200])
            names,xml=widget_on_home("d5")
            placed=len(names)>0
            note("placed after drag: %s"%placed)
    if not placed and cell:
        # 3) motionevent long-press drag
        sh("adb shell input keyevent 3"); time.sleep(2)
        sh("adb shell input swipe 540 1150 540 1150 1200"); time.sleep(3)
        xml=dump("m1"); ns=nodes(xml)
        w=find(ns,"Widgets","الودجات")
        if w: tap(w,5)
        xml=dump("m2"); ns=nodes(xml)
        s=[x for x in ns if x["cls"].endswith("EditText")]
        if s:
            tap(s[0],2); sh("adb shell input text pill"); time.sleep(4)
            xml=dump("m3"); ns=nodes(xml)
        cell=find(ns,"Prayer Pill","كبسولة الصلاة")
        if cell:
            x1,y1=cell["cx"],cell["cy"]; x2,y2=540,900
            sh("adb shell input motionevent DOWN %d %d"%(x1,y1)); time.sleep(1.2)
            for i in range(1,9):
                sh("adb shell input motionevent MOVE %d %d"%(x1+(x2-x1)*i//8, y1+(y2-y1)*i//8)); time.sleep(0.15)
            time.sleep(0.5)
            sh("adb shell input motionevent UP %d %d"%(x2,y2)); time.sleep(6)
            f=focus(); note("focus after move-drag: %s"%f.replace("\n"," | ")[:120])
            xml=dump("m4"); ns=summ("m4",xml); shot("m4_after_drag")
            note("after move-drag: %s"%"; ".join((x["desc"] or x["text"])[:20] for x in ns if (x["text"] or x["desc"]))[:200])
            names,xml=widget_on_home("m5")
            placed=len(names)>0
            note("placed after move-drag: %s"%placed)

note("FINAL placed: %s"%placed)
note("appwidgets: %s"%sh("adb shell dumpsys appwidget | grep -iE 'com.kami|appWidgetId' | head -20").replace("\n"," | ")[:400])
open("%s/log.txt"%OUT,"w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime|AppWidget|RemoteViews|kami' | tail -120"))
open("%s/crash.txt"%OUT,"w").write(sh("adb logcat -d -b crash"))
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
print("DONE")
