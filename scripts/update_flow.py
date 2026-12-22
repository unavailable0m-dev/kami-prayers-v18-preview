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
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else ""),y1=y1,y2=y2))
    return out
def find(ns,pat):
    for n in ns:
        if n["text"] and re.search(pat,n["text"]): return n
def labels(ns): return [n["text"][:36] for n in ns if n["text"]]
def tap(n,why):
    print(f"-- tap [{why}] '{n['text'][:40]}'",flush=True); sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def scroll(): sh("adb shell input swipe 540 1800 540 800 400"); time.sleep(2)

print("== about-row flow", flush=True)
ns=nodes(dump("u0")); print("u0:",labels(ns)[:12],flush=True)
# make sure we are on settings
for i in range(3):
    if find(ns, r"عن التطبيق|الإعدادات|الاعدادات"): break
    sh("adb shell input tap 972 2268"); time.sleep(4); ns=nodes(dump(f"u{i}"))
    print(f"u{i}:",labels(ns)[:12],flush=True)
about=find(ns, r"^عن التطبيق$")
for i in range(5):
    if about: break
    scroll(); ns=nodes(dump(f"us{i}")); about=find(ns, r"عن التطبيق")
    print(f"us{i}:",labels(ns)[:12],flush=True)
if about:
    tap(about,"about"); ns=nodes(dump("about")); print("about:",labels(ns),flush=True); shot("23_about")
    row=find(ns, r"التحقق من وجود تحديث")
    if row:
        print("RESULT: about row present",flush=True); tap(row,"about-row"); time.sleep(5)
        ns=nodes(dump("upd")); print("after row:",labels(ns),flush=True); shot("24_update_screen")
    else:
        print("RESULT: about row NOT found",flush=True)
else:
    print("RESULT: about entry NOT found",flush=True)
# update screen
if not find(ns, r"^تحديث$|^تحديث الآن$"):
    b=find(ns, r"التحقق من وجود تحديث")
    if b:
        tap(b,"check"); time.sleep(12); ns=nodes(dump("upd2")); print("after check:",labels(ns),flush=True); shot("25_after_check")
inst=find(ns, r"^تحديث الآن$") or find(ns, r"^تحديث$")
if inst and find(ns, r"تحديث متاح"):
    print("RESULT: update available shown",flush=True); tap(inst,"install-now")
    for i in range(20):
        time.sleep(8); shot(f"26_dl_{i:02d}"); ns=nodes(dump(f"dl{i}"))
        print(i,labels(ns)[:10],flush=True)
        pkg=find(ns, r"^(Update|تحديث|Install|تثبيت)$")
        if pkg:
            tap(pkg,"installer-confirm"); time.sleep(25); ns=nodes(dump("done")); print("after install:",labels(ns),flush=True); shot("27_after_install")
            d=find(ns, r"^(Done|تم|Open|فتح)$")
            if d: tap(d,"close")
            break
        if find(ns, r"فشل|تعذر"): print("RESULT: download failed",flush=True); break
else:
    print("RESULT: no update available state",flush=True)
print("== end",flush=True)
