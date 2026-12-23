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
        out.append(dict(x=(x1+x2)//2, y=(y1+y2)//2, text=(t.group(1) if t else "")))
    return out
def exact(ns, t):
    for n in ns:
        if n["text"] == t: return n
def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]): return n
def labels(ns): return [n["text"][:42] for n in ns if n["text"]]
def tap(n, why):
    print(f"-- tap [{why}] '{n['text'][:42]}'", flush=True); sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{PHASE}_{n}.png")

print(f"== phase {PHASE}", flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
print(sh("adb shell am start -W -n com.kami.prayers/com.kami.updater.UpdateActivity --ez auto true"), flush=True)
time.sleep(8); ns = nodes(dump("0")); print("screen:", labels(ns)[:10], flush=True); shot("1_open")

install = None
for i in range(14):
    install = exact(ns, "تحديث الآن")
    if install: break
    time.sleep(3); ns = nodes(dump(f"w{i}"))
if not install:
    print("ABORT: no update offered", flush=True); shot("no_update"); sys.exit(1)
tap(install, "update-now"); time.sleep(4); shot("2_progress")

# wait for either the installer or the "small update not available" state
state = None; ns = None
for i in range(60):
    ns = nodes(dump(f"d{i}")); labs = labels(ns)
    if labs: print(f"d{i}:", labs[:6], flush=True)
    if find(ns, "التحديث الصغير غير متاح"):
        state = "offer_full"; shot("3_offer_full"); break
    for t in ("تثبيت", "تحديث", "Install", "Update"):
        c = exact(ns, t)
        if c and ("installer" in (c.get("text") or "") or True) and find(ns, "تحديث"):
            pass
    hit = exact(ns, "تحديث") if find(ns, "Do you want to update") else None
    if hit is None and find(ns, "Do you want to update"):
        hit = exact(ns, "Update")
    if hit:
        state = "installer"; shot("4_installer"); tap(hit, "installer"); break
    if find(ns, "تم تجهيز التحديث"):
        shot(f"2_status_{i}")
    time.sleep(3)

if state == "offer_full":
    full = find(ns, "تنزيل النسخة الكاملة")
    if full:
        print("RESULT: offered the full download explicitly", flush=True)
        tap(full, "full-download")
        for i in range(60):
            ns = nodes(dump(f"f{i}"))
            if find(ns, "Do you want to update"):
                shot("5_installer"); tap(exact(ns, "Update") or exact(ns, "تحديث"), "installer"); break
            if find(ns, "جارٍ تنزيل النسخة الكاملة") or find(ns, "جارٍ تنزيل التحديث الكامل"):
                shot(f"5_progress_{i}")
            time.sleep(3)

for i in range(20):
    time.sleep(3)
    code = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
    print("versionCode:", code, flush=True)
    if "versionCode=12" in code: break
shot("9_after"); print("DONE state=" + str(state), flush=True)
