import re, subprocess, time, os, sys
PHASE = sys.argv[1] if len(sys.argv) > 1 else "A"
OUT = "out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{PHASE}_{tag}.xml >/dev/null 2>&1")
    p = f"{OUT}/ui_{PHASE}_{tag}.xml"
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out = []
    for m in re.finditer(r"<node[^>]*>", xml):
        s = m.group(0); b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1, y1, x2, y2 = map(int, b.groups()); t = re.search(r'\btext="([^"]*)"', s)
        pkg = re.search(r'package="([^"]*)"', s)
        out.append(dict(x=(x1+x2)//2, y=(y1+y2)//2, text=(t.group(1) if t else ""), pkg=(pkg.group(1) if pkg else "")))
    return out
def exact(ns, t):
    for n in ns:
        if n["text"] == t: return n
    return None
def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]): return n
    return None
def labels(ns): return [n["text"][:38] for n in ns if n["text"]]
def tap(n, why):
    print(f"-- tap [{why}] '{n['text'][:38]}'", flush=True); sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{PHASE}_{n}.png")

print(f"== phase {PHASE}: update activity direct", flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
print(sh("adb shell am start -W -n com.kami.prayers/com.kami.updater.UpdateActivity --ez auto true"), flush=True)
time.sleep(8); ns = nodes(dump("0")); print("screen:", labels(ns)[:10], flush=True); shot("1_open")

inst = None
for i in range(14):
    inst = exact(ns, "تحديث الآن") or find(ns, "تحديث الآن")
    if inst: break
    time.sleep(3); ns = nodes(dump(f"w{i}")); print(f"w{i}:", labels(ns)[:8], flush=True)
if not inst:
    print("ABORT: no update offered", flush=True); shot("no_update"); sys.exit(1)
tap(inst, "update-now"); time.sleep(4); shot("2_progress")
done = False
for i in range(40):
    ns = nodes(dump(f"d{i}")); labs = labels(ns)
    if labs: print(f"d{i}:", labs[:6], flush=True)
    hit = None
    for t in ("تثبيت", "تحديث", "Install", "Update"):
        c = exact(ns, t)
        if c and ("installer" in c["pkg"] or "package" in c["pkg"] or "permission" in c["pkg"]):
            hit = c; break
    if hit:
        shot("3_installer"); tap(hit, "installer"); done = True; break
    if find(ns, "تم تجهيز التحديث") or find(ns, "تم تنزيل النسخة الكاملة"):
        shot(f"2_status_{i}")
    time.sleep(3)
if not done: print("WARN: installer not seen", flush=True); shot("no_installer")
for i in range(20):
    time.sleep(3)
    code = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
    print("versionCode:", code, flush=True)
    if "versionCode=12" in code: break
shot("4_after"); print("DONE", flush=True)
