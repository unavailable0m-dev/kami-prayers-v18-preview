import re, subprocess, time, os
OUT = "out"
os.makedirs(OUT, exist_ok=True)

def sh(c):
    return subprocess.run(c, shell=True, text=True, capture_output=True).stdout

def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml")
    p = f"{OUT}/ui_{tag}.xml"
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
        d = re.search(r'content-desc="([^"]*)"', s)
        out.append(dict(x=(x1 + x2) // 2, y=(y1 + y2) // 2,
                        text=((t.group(1) if t else "") or (d.group(1) if d else "")),
                        cls=(re.search(r'class="([^"]*)"', s).group(1) if re.search(r'class="([^"]*)"', s) else "")))
    return out

def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]):
            return n
    return None

def labels(ns):
    return [n["text"][:36] for n in ns if n["text"]]

def tap(n, why):
    print(f"-- tap [{why}] '{n['text'][:40]}' at {n['x']},{n['y']}", flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}")
    time.sleep(3)

def shot(name):
    sh(f"adb exec-out screencap -p > {OUT}/{name}.png")

def scroll():
    sh("adb shell input swipe 540 1900 540 700 400")
    time.sleep(2)

print("== flow start", flush=True)
ns = nodes(dump("s0"))
print("s0:", labels(ns), flush=True)

# 1. accessibility explanation screen
if find(ns, "المتابعة بدون الصلاحية"):
    tap(find(ns, "المتابعة بدون الصلاحية"), "skip-accessibility")
    ns = nodes(dump("s1"))
    print("s1:", labels(ns), flush=True)

# 2. update dialog
if find(ns, "تحديث متاح"):
    shot("21_update_dialog")
    print("RESULT: startup update dialog shown", flush=True)
    later = find(ns, "لاحقًا")
    if later:
        tap(later, "later")
    ns = nodes(dump("s2"))
    print("s2:", labels(ns), flush=True)

# 3. first-run setup
for i in range(6):
    if not find(ns, "تأكيد وفتح التطبيق"):
        break
    c = find(ns, "اختيار المدينة")
    if c:
        tap(c, "choose-city")
        ns = nodes(dump(f"setup_city_{i}"))
        print("city:", labels(ns), flush=True)
        opt = None
        for n in ns:
            if n["cls"].endswith("TextView") and n["text"] and len(n["text"]) > 3 and not re.search(r"اختيار|تأكيد|تحديث|لاحق", n["text"]):
                opt = n
                break
        if opt:
            tap(opt, "city-option")
    ns = nodes(dump(f"setup_after_city_{i}"))
    print("after city:", labels(ns), flush=True)
    m = find(ns, "اختيار طريقة الحساب")
    if m:
        tap(m, "choose-method")
        ns = nodes(dump(f"setup_method_{i}"))
        print("method:", labels(ns), flush=True)
        opt = None
        for n in ns:
            if n["cls"].endswith("TextView") and n["text"] and len(n["text"]) > 3 and not re.search(r"اختيار|تأكيد|تحديث|لاحق", n["text"]):
                opt = n
                break
        if opt:
            tap(opt, "method-option")
        ns = nodes(dump(f"setup_after_method_{i}"))
    ok = find(ns, "تأكيد وفتح التطبيق")
    if ok:
        tap(ok, "confirm-setup")
        time.sleep(6)
        ns = nodes(dump(f"setup_done_{i}"))
        print("setup done:", labels(ns), flush=True)

shot("22_after_setup")

# 4. settings tab -> about
for attempt in range(3):
    sh("adb shell input tap 972 2268")   # 5th tab
    time.sleep(4)
    ns = nodes(dump(f"settings_{attempt}"))
    print("settings:", labels(ns), flush=True)
    about = find(ns, "عن التطبيق")
    for _ in range(4):
        if about:
            break
        scroll()
        ns = nodes(dump(f"settings_scroll_{attempt}"))
        about = find(ns, "عن التطبيق")
    if about:
        tap(about, "about")
        ns = nodes(dump("about"))
        print("about:", labels(ns), flush=True)
        shot("23_about")
        row = find(ns, "التحقق من وجود تحديث")
        if row:
            print("RESULT: about row present", flush=True)
            tap(row, "about-row")
            time.sleep(4)
            ns = nodes(dump("about_row_opened"))
            print("after row:", labels(ns), flush=True)
            shot("24_about_row_opened")
            break
        else:
            print("RESULT: about row NOT found", flush=True)
            break

# 5. update screen -> download -> install
ns = nodes(dump("upd0"))
if not find(ns, "تحديث الآن"):
    btn = find(ns, "التحقق من وجود تحديث")
    if btn:
        tap(btn, "check")
        time.sleep(12)
        ns = nodes(dump("upd1"))
        print("after check:", labels(ns), flush=True)
        shot("25_after_check")
inst = find(ns, "تحديث الآن")
if inst:
    print("RESULT: update available screen shown", flush=True)
    tap(inst, "install-now")
    for i in range(20):
        time.sleep(8)
        shot(f"26_download_{i:02d}")
        ns = nodes(dump(f"dl_{i:02d}"))
        labs = labels(ns)
        print(i, labs[:10], flush=True)
        pkg = find(ns, r"^(Update|تحديث|Install|تثبيت)$")
        if pkg:
            tap(pkg, "installer-confirm")
            time.sleep(25)
            ns = nodes(dump("after_install"))
            print("after install:", labels(ns), flush=True)
            shot("27_after_install")
            done = find(ns, r"^(Done|تم|Open|فتح)$")
            if done:
                tap(done, "close-installer")
            break
        if find(ns, "فشل|تعذر"):
            print("RESULT: download failed", flush=True)
            break
print("== flow end", flush=True)
