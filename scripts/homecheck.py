# What is actually on the emulator's home screen right now?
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
        c=re.search(r'class="([^"]*)"', s); v=re.search(r'resource-id="([^"]*)"', s)
        out.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,text=(t.group(1) if t else ""),
                        desc=(d.group(1) if d else ""),cls=(c.group(1) if c else ""),
                        rid=(v.group(1) if v else "")))
    return out
def shot(n): sh("adb exec-out screencap -p > %s/%s.png"%(OUT,n)); return os.path.getsize("%s/%s.png"%(OUT,n))
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
note("boot completed")
sh("adb shell settings put global hide_error_dialogs 1")
note(sh("adb install -r -g test/app3.apk").strip()[-60:])
# let the app register its providers, then look at the launcher untouched
sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(12)
sh("adb shell am force-stop "+PKG); time.sleep(2)
for i in range(4):
    xml=dump("home%d"%i); ns=nodes(xml)
    for n in ns:
        if "isn't responding" in (n["text"] or "") or "Close app" in (n["text"] or ""):
            w=[x for x in ns if x["text"] in ("Wait","انتظار")]
            if w: sh("adb shell input tap %d %d"%((w[0]["x1"]+w[0]["x2"])//2,(w[0]["y1"]+w[0]["y2"])//2))
            time.sleep(2); break
    else:
        break
shot("home_screen")
xml=dump("home_final"); ns=nodes(xml)
note("home nodes: %d"%len(ns))
for n in ns:
    hay=(n["desc"] or "")+" "+(n["text"] or "")
    if hay.strip():
        note("  [%4d,%4d][%4d,%4d] %-40s %s"%(n["x1"],n["y1"],n["x2"],n["y2"],hay[:40],n["cls"].split(".")[-1]))
w=[n for n in ns if "kami" in (n["rid"] or "")]
note("kami views on home: %d"%len(w))
for n in w[:20]:
    note("  id=%s [%d,%d][%d,%d]"%(n["rid"].split("/")[-1],n["x1"],n["y1"],n["x2"],n["y2"]))
note("dumpsys: %s"%sh("adb shell dumpsys appwidget | grep -cE 'com.kami'").strip())
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
print("DONE")
