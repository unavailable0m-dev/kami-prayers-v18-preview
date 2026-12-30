import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PKG="com.appslab.liquidglass.widgets"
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
        k=re.search(r'clickable="([^"]*)"', s); c=re.search(r'class="([^"]*)"', s)
        out.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,cx=(x1+x2)//2,cy=(y1+y2)//2,
                        text=(t.group(1) if t else ""), desc=(d.group(1) if d else ""),
                        clk=(k.group(1)=="true" if k else False), cls=(c.group(1) if c else "")))
    return out
def texts(ns): return "; ".join(((n["text"] or n["desc"])[:30]) for n in ns if (n["text"] or n["desc"]))
def shot(n): sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))
def find(ns,*w):
    for n in ns:
        hay=(n["text"] or "")+" "+(n["desc"] or "")
        if any(x.lower() in hay.lower() for x in w): return n
    return None
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
note("boot ok")
sh("adb shell settings put global hide_error_dialogs 1")
note(sh("adb install -r -g test/lgw.apk 2>&1").strip()[-80:])
sh("adb shell am start -n %s/com.appslab.liquidglass.widgets.MainActivity" % PKG); time.sleep(14)
xml=dump("l0"); ns=nodes(xml); shot("l0_launch")
note("launch: %d nodes | %s" % (len(ns), texts(ns))[:600])
# walk: try obvious entry points, dumping each time
for tag, words in (("l1", ("Settings","Set","gear","More")), ("l2", ("Glass Mode","Glass","Appearance","Customise","Customize"))):
    n = find(ns, *words)
    if not n:
        clickable=[x for x in ns if x["clk"] and x["y1"]>1800]
        n = clickable[-1] if clickable else None
    if n:
        note("%s tap '%s' at %d,%d" % (tag, (n["text"] or n["desc"])[:24], n["cx"], n["cy"]))
        sh("adb shell input tap %d %d" % (n["cx"], n["cy"])); time.sleep(6)
        xml=dump(tag); ns=nodes(xml); shot(tag)
        note("%s: %d nodes | %s" % (tag, len(ns), texts(ns))[:600])
# look for the Glass Mode row anywhere on screen
gm = find(ns, "Glass Mode")
if gm:
    note("Glass Mode row at y=%d: '%s'" % (gm["cy"], (gm["text"] or gm["desc"])[:40]))
    sh("adb shell input tap %d %d" % (gm["cx"], gm["cy"])); time.sleep(6)
    xml=dump("l3"); ns=nodes(xml); shot("l3_glassmode")
    note("glass mode page: %d nodes | %s" % (len(ns), texts(ns))[:700])
else:
    note("Glass Mode row not on the current page")
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
open("%s/crash.txt"%OUT,"w",encoding="utf-8",errors="replace").write(sh("adb logcat -d -b crash"))
print("DONE")
