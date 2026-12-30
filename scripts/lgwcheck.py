import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PKG="com.appslab.liquidglass.widgets"
SVC=PKG+"/"+PKG+".services.GlassAccessibilityService"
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
        k=re.search(r'clickable="([^"]*)"', s)
        out.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,cx=(x1+x2)//2,cy=(y1+y2)//2,
                        text=(t.group(1) if t else ""), desc=(d.group(1) if d else ""),
                        clk=(k.group(1)=="true" if k else False)))
    return out
def texts(ns): return "; ".join(((n["text"] or n["desc"])[:28]) for n in ns if (n["text"] or n["desc"]))
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def find(ns,*w):
    for n in ns:
        hay=((n["text"] or "")+" "+(n["desc"] or "")).lower()
        if any(x.lower() in hay for x in w): return n
    return None
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
sh("adb shell settings put global hide_error_dialogs 1")
note(sh("adb install -r -g test/lgw.apk 2>&1").strip()[-60:])
sh('adb shell settings put secure enabled_accessibility_services %s' % SVC)
sh('adb shell settings put secure accessibility_enabled 1')
note("a11y enabled: %s" % sh('adb shell settings get secure enabled_accessibility_services').strip())
sh("adb shell am start -n %s/com.appslab.liquidglass.widgets.MainActivity" % PKG); time.sleep(12)
LABELS=("Glass Mode","Continue","Next","Allow permission","GOT IT","Got it","Settings","Customise","Customize","Set up","Get started")
for step in range(10):
    xml=dump("w%d"%step); ns=nodes(xml); shot("w%d"%step)
    note("step %d: %d nodes | %s" % (step, len(ns), texts(ns))[:520])
    if find(ns, "Glass Mode") and len([x for x in ns if "static" in ((x["text"] or "")+(x["desc"] or "")).lower()])>0:
        note("glass mode chooser visible at step %d" % step); break
    target=None
    for lab in LABELS:
        target = find(ns, lab)
        if target: break
    if not target:
        clk=[x for x in ns if x["clk"] and x["y1"]>1700]
        target = clk[-1] if clk else None
    if not target:
        note("nothing to tap at step %d" % step); break
    note("tap '%s' at %d,%d" % (((target["text"] or target["desc"])[:24]), target["cx"], target["cy"]))
    sh("adb shell input tap %d %d" % (target["cx"], target["cy"])); time.sleep(5)
# try to open the chooser if the row is there
xml=dump("final"); ns=nodes(xml)
row = find(ns, "Glass Mode")
if row:
    sh("adb shell input tap %d %d" % (row["cx"], row["cy"])); time.sleep(5)
    xml=dump("chooser"); ns=nodes(xml); shot("chooser")
    note("chooser: %d nodes | %s" % (len(ns), texts(ns))[:700])
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
open("%s/crash.txt"%OUT,"w",encoding="utf-8",errors="replace").write(sh("adb logcat -d -b crash"))
print("DONE")
