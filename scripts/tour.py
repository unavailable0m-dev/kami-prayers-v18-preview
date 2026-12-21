import re, subprocess, time, os

OUT = "out"
os.makedirs(OUT, exist_ok=True)
ANR = re.compile(r"isn't responding|Not responding|لا يستجيب", re.I)
TABNAMES = re.compile(r"^(الصلاة|المواقيت|القبلة|المسبحة|التسبيح|الأذكار|الاذكار|الإعدادات|الاعدادات|Settings|Prayer|Qibla|Tasbih|Adhkar)$")

def sh(cmd):
    return subprocess.run(cmd, shell=True, text=True, capture_output=True).stdout

def screen_size():
    m = re.search(r"(\d+)x(\d+)", sh("adb shell wm size"))
    return (int(m.group(1)), int(m.group(2))) if m else (1080, 2400)

def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml")
    p = f"{OUT}/ui_{tag}.xml"
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

NODE = re.compile(r"<node[^>]*>")

def nodes(xml):
    res = []
    for m in NODE.finditer(xml):
        s = m.group(0)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b:
            continue
        x1, y1, x2, y2 = map(int, b.groups())
        t = re.search(r'\btext="([^"]*)"', s)
        d = re.search(r'content-desc="([^"]*)"', s)
        c = re.search(r'class="([^"]*)"', s)
        res.append(dict(cls=(c.group(1) if c else ""), x1=x1, y1=y1, x2=x2, y2=y2,
                        text=(t.group(1) if t else ""),
                        desc=(d.group(1) if d else ""),
                        clickable='clickable="true"' in s))
    return res

def labels(ns):
    return [(n["text"] or n["desc"])[:60] for n in ns if (n["text"] or n["desc"])]

def find(ns, pat):
    for n in ns:
        lab = (n["text"] or n["desc"]).strip()
        if lab and re.search(pat, lab):
            return n
    return None

def tap(x, y):
    sh(f"adb shell input tap {x} {y}")

def tap_node(n, why):
    cx, cy = (n["x1"] + n["x2"]) // 2, (n["y1"] + n["y2"]) // 2
    print(f"-- tap [{why}] '{n['text'] or n['desc']}' at {cx},{cy}", flush=True)
    tap(cx, cy)
    time.sleep(5)

def first_option(ns, prefer=None):
    if prefer:
        n = find(ns, prefer)
        if n:
            return n
    opts = [x for x in ns if x["clickable"] and (x["text"] or x["desc"])
            and not re.search(r"إلغاء|رجوع|إغلاق|close|cancel", x["text"] or x["desc"])
            and x["y1"] > 300]
    return opts[0] if opts else None

def sheet_open(tag, title):
    ns = nodes(dump(tag))
    print(f"-- {tag} labels:", labels(ns)[:12], flush=True)
    return find(ns, title) is not None, ns

def shot(name):
    subprocess.run(f"adb exec-out screencap -p > {OUT}/{name}", shell=True)

def clear_anr(tag):
    ns = nodes(dump(tag))
    if any(ANR.search(l) for l in labels(ns)):
        n = find(ns, r"^Wait$") or find(ns, r"^Close app$") or find(ns, r"^انتظار$")
        if n:
            tap_node(n, "dismiss-anr")
            time.sleep(4)
            return True
    return False

W, H = screen_size()
print("screen", W, H, flush=True)

# wait until the app's own UI is in front, clearing system ANR dialogs
ns = []
for i in range(12):
    ns = nodes(dump(f"w{i}"))
    labs = labels(ns)
    print(f"-- probe {i}:", labs[:6], flush=True)
    if any(ANR.search(l) for l in labs):
        n = find(ns, r"^Wait$") or find(ns, r"^Close app$") or find(ns, r"^انتظار$")
        if n:
            tap_node(n, "dismiss-anr")
            time.sleep(4)
            continue
    if find(ns, r"المتابعة بدون") or find(ns, r"خلّينا نضبط") or find(ns, TABNAMES):
        break
    time.sleep(6)

# 1) skip the widget-glass accessibility explainer
for i in range(3):
    ns = nodes(dump(f"a{i}"))
    n = find(ns, r"المتابعة بدون")
    if not n:
        print("-- no accessibility screen", flush=True)
        break
    tap_node(n, "skip-accessibility")

# 2) first-run city + calculation method setup
ns = nodes(dump("setup"))
print("-- setup labels:", labels(ns), flush=True)
if find(ns, r"خلّينا نضبط المواقيت"):
    n = find(ns, r"اختيار المدينة")
    if n:
        tap_node(n, "open-city-picker")
        shot("03_city_picker.png")
        ns2 = nodes(dump("city"))
        print("-- city picker labels:", labels(ns2)[:40], flush=True)
        pick = first_option(ns2, r"طنطا|Tanta|القاهرة|Cairo|مصر|Egypt")
        if pick:
            tap_node(pick, "pick-city")
            time.sleep(3)
            still, ns3 = sheet_open("city2", r"اختار المدينة")
            if still and pick:
                tap_node(pick, "pick-city-retry")
                time.sleep(3)
    ns = nodes(dump("setup2"))
    print("-- after city:", labels(ns), flush=True)
    n = find(ns, r"اختيار طريقة الحساب")
    if n:
        tap_node(n, "open-method-picker")
        shot("04_method_picker.png")
        for attempt in range(3):
            ns2 = nodes(dump(f"method{attempt}"))
            print(f"-- method picker labels ({attempt}):", labels(ns2)[:10], flush=True)
            pick = find(ns2, r"Egyptian|Egypt")
            if not pick:
                pick = first_option(ns2)
            if not pick:
                break
            tap_node(pick, f"pick-method-{attempt}")
            time.sleep(3)
            still, _ = sheet_open(f"mcheck{attempt}", r"اختار طريقة الحساب")
            if not still:
                print("-- method sheet closed", flush=True)
                break
        shot("05_method_picked.png")
    ns = nodes(dump("setup3"))
    print("-- before confirm:", labels(ns), flush=True)
    for attempt in range(3):
        n = find(ns, r"تأكيد وفتح التطبيق")
        if not n:
            break
        tap_node(n, f"confirm-setup-{attempt}")
        time.sleep(8)
        ns = nodes(dump(f"afterconfirm{attempt}"))
        labs = labels(ns)
        print(f"-- after confirm ({attempt}):", labs[:12], flush=True)
        if not find(ns, r"خلّينا نضبط المواقيت"):
            break
    shot("06_home.png")

# 3) tour the tabs
ns = nodes(dump("nav"))
print("-- nav labels:", labels(ns)[:30], flush=True)
tabs = [n for n in ns if TABNAMES.match((n["text"] or n["desc"]).strip())]
if len(tabs) < 3:
    cands = [n for n in ns if n["clickable"] and n["y1"] > H * 0.78
             and (n["x2"] - n["x1"]) < W * 0.5 and n["y2"] > n["y1"]]
    seen, tabs = set(), []
    for n in sorted(cands, key=lambda n: (n["x1"] + n["x2"]) // 2):
        cx = (n["x1"] + n["x2"]) // 2
        k = round(cx / (W / 20))
        if k in seen:
            continue
        seen.add(k)
        tabs.append(n)
print("-- tab targets:", [(n["x1"], n["x2"], (n["text"] or n["desc"])) for n in tabs], flush=True)
if len(tabs) < 3:
    print("-- fallback 5-slot bottom bar", flush=True)
    y = int(H * 0.945)
    tabs = [dict(x1=int(W * i / 5), x2=int(W * (i + 1) / 5), y1=y, y2=y, text=f"slot{i}", desc="") for i in range(5)]

sh("adb shell rm -f /sdcard/preview.mp4")
subprocess.Popen("adb shell screenrecord --bit-rate 6000000 --time-limit 150 /sdcard/preview.mp4", shell=True)
time.sleep(3)

for i, n in enumerate(tabs, start=1):
    clear_anr(f"pre{i}")
    cx, cy = (n["x1"] + n["x2"]) // 2, (n["y1"] + n["y2"]) // 2
    print(f"-- tap tab {i} at {cx},{cy}", flush=True)
    tap(cx, cy)
    time.sleep(8)
    tap(cx, cy)
    time.sleep(8)
    shot(f"1{i}_tab{i}.png")
    print(f"-- tab {i} labels:", labels(nodes(dump(f"tab{i}")))[:25], flush=True)
    time.sleep(2)

sh("adb shell pkill -INT screenrecord || adb shell killall -INT screenrecord")
time.sleep(4)
sh("adb pull /sdcard/preview.mp4 out/preview.mp4")
print("video:", sh("ls -l out/preview.mp4"), flush=True)
