import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml"); sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml")
    p=f"{OUT}/ui_{tag}.xml"
    return open(p,encoding="utf-8",errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups()); t=re.search(r'\btext="([^"]*)"',s)
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else "")))
    return out
def tap(n): sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def find(ns,txt):
    for n in ns:
        if n["text"]==txt: return n
# 1) clear the accessibility explainer
for i in range(10):
    ns=nodes(dump(f"p{i}"))
    labs=[n["text"][:24] for n in ns if n["text"]]
    print("prep",i,labs[:5],flush=True)
    skip=find(ns,"المتابعة بدون الصلاحية")
    if skip:
        tap(skip); continue
    if find(ns,"تحديث متاح") or find(ns,"خلّينا نضبط المواقيت"):
        break
    time.sleep(4)
# 2) dismiss the update dialog when it shows
for i in range(12):
    ns=nodes(dump(f"q{i}"))
    labs=[n["text"][:24] for n in ns if n["text"]]
    print("dlg",i,labs[:5],flush=True)
    if find(ns,"تحديث متاح"):
        sh(f"adb exec-out screencap -p > {OUT}/21_update_dialog.png")
        later=find(ns,"لاحقًا")
        print("RESULT: update dialog shown; tapping لاحقًا",flush=True)
        if later: tap(later)
        time.sleep(2)
        ns=nodes(dump("q_after"))
        print("after later:",[n["text"][:24] for n in ns if n["text"]][:6],flush=True)
        break
    if find(ns,"خلّينا نضبط المواقيت"):
        print("RESULT: no dialog (already dismissed or check pending)",flush=True)
        break
    time.sleep(5)
