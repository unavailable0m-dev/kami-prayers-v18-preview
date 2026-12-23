import re, subprocess, time, os, sys

PHASE = sys.argv[1] if len(sys.argv) > 1 else "A"
OUT = "out"
os.makedirs(OUT, exist_ok=True)


def sh(c):
    return subprocess.run(c, shell=True, text=True, capture_output=True).stdout


def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{PHASE}_{tag}.xml >/dev/null 2>&1")
    p = f"{OUT}/ui_{PHASE}_{tag}.xml"
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def nodes(xml):
    out = []
    for m in re.finditer(r"<node[^>]*>", xml):
        s = m.group(0)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b:
            continue
        x1, y1, x2, y2 = map(int, b.groups())
        t = re.search(r'\btext="([^"]*)"', s)
        pkg = re.search(r'package="([^"]*)"', s)
        out.append(dict(x=(x1 + x2) // 2, y=(y1 + y2) // 2,
                        text=(t.group(1) if t else ""), pkg=(pkg.group(1) if pkg else "")))
    return out


def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]):
            return n
    return None


def labels(ns):
    return [n["text"][:40] for n in ns if n["text"]]


def tap(n, why):
    print(f"-- tap [{why}] '{n['text'][:40]}' at {n['x']},{n['y']}", flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}")
    time.sleep(3)


def shot(name):
    sh(f"adb exec-out screencap -p > {OUT}/{PHASE}_{name}.png")


def scroll():
    sh("adb shell input swipe 540 1800 540 800 400")
    time.sleep(2)


print(f"== phase {PHASE}: about row -> update -> install", flush=True)
ns = nodes(dump("0"))
print("screen:", labels(ns)[:14], flush=True)

# get to Settings
for i in range(4):
    if find(ns, r"عن التطبيق|الإعدادات|الاعدادات"):
        break
    sh("adb shell input tap 972 2268")
    time.sleep(4)
    ns = nodes(dump(f"s{i}"))
    print(f"s{i}:", labels(ns)[:14], flush=True)

about = find(ns, r"^عن التطبيق$")
for i in range(6):
    if about:
        break
    scroll()
    ns = nodes(dump(f"sc{i}"))
    about = find(ns, r"عن التطبيق")
    print(f"sc{i}:", labels(ns)[:14], flush=True)
if not about:
    print("ABORT: about card not found", flush=True)
    shot("no_about")
    sys.exit(1)

tap(about, "about")
ns = nodes(dump("about"))
print("about:", labels(ns), flush=True)
shot("1_about")

row = find(ns, r"التحقق من وجود تحديث")
if not row:
    print("ABORT: update row not found", flush=True)
    sys.exit(1)
tap(row, "update row")
ns = nodes(dump("upd"))
print("update screen:", labels(ns), flush=True)
shot("2_update_screen")

# the update screen checks on open (auto); wait for the install button
install = None
for i in range(12):
    install = find(ns, r"^تحديث الآن$")
    if install:
        break
    time.sleep(3)
    ns = nodes(dump(f"u{i}"))
    print(f"u{i}:", labels(ns)[:10], flush=True)
if not install:
    print("ABORT: no update offered", flush=True)
    shot("no_update")
    sys.exit(1)

tap(install, "update now")
time.sleep(5)
shot("3_progress")

# wait for the installer to come up
installed_dialog = False
for i in range(40):
    ns = nodes(dump(f"w{i}"))
    if find(ns, r"تجهيز التحديث|تنزيل النسخة الكاملة|جارٍ فتح مثبّت"):
        print("status:", labels(ns)[:6], flush=True)
    hit = find(ns, r"^(تثبيت|تحديث|Install|Update)$")
    if hit and ("packageinstaller" in hit["pkg"] or "permissioncontroller" in hit["pkg"] or "package" in hit["pkg"]):
        shot("4_installer")
        tap(hit, "installer confirm")
        installed_dialog = True
        break
    if find(ns, r"تم تجهيز التحديث|تم تنزيل النسخة الكاملة"):
        shot(f"3_status_{i}")
    time.sleep(3)

if not installed_dialog:
    print("WARN: installer dialog not seen", flush=True)
    shot("no_installer")

# wait for the install to finish
for i in range(20):
    time.sleep(3)
    code = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
    print("versionCode:", code, flush=True)
    if "versionCode=12" in code:
        break

shot("5_after")
print("DONE", flush=True)
