import re, subprocess, time, os, sys

OUT = "out"
os.makedirs(OUT, exist_ok=True)

def sh(cmd):
    return subprocess.run(cmd, shell=True, text=True, capture_output=True).stdout

def screen_size():
    s = sh("adb shell wm size")
    m = re.search(r"(\d+)x(\d+)", s)
    return (int(m.group(1)), int(m.group(2))) if m else (1080, 2400)

def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml")
    p = f"{OUT}/ui_{tag}.xml"
    if not os.path.exists(p):
        return ""
    return open(p, encoding="utf-8", errors="replace").read()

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
        res.append(dict(x1=x1, y1=y1, x2=x2, y2=y2,
                        text=(t.group(1) if t else ""),
                        desc=(d.group(1) if d else ""),
                        cls=(c.group(1) if c else ""),
                        clickable='clickable="true"' in s,
                        scrollable='scrollable="true"' in s))
    return res

def tap(x, y):
    sh(f"adb shell input tap {x} {y}")

def shot(name):
    subprocess.run(f"adb exec-out screencap -p > {OUT}/{name}", shell=True)

W, H = screen_size()
print("screen", W, H, flush=True)

AFFIRM = re.compile(r"(بدون|تخطي|skip|not now|later|متابعة|continue|next|التالي|حفظ|save|done|تم|"
                    r"ابدأ|start|موافق|ok|allow|السماح|got it|حسنا)", re.I)
BLOCK = re.compile(r"(إعدادات إمكانية الوصول|accessibility settings|فتح إعدادات)", re.I)

# walk through first-run screens until a bottom navigation bar shows up
def bottom_candidates(ns):
    cands = [n for n in ns if n["clickable"] and n["y1"] > H * 0.78
             and (n["x2"] - n["x1"]) < W * 0.5 and n["y2"] > n["y1"]]
    seen, tabs = set(), []
    for n in sorted(cands, key=lambda n: (n["x1"] + n["x2"]) // 2):
        cx = (n["x1"] + n["x2"]) // 2
        key = round(cx / (W / 20))
        if key in seen:
            continue
        seen.add(key)
        tabs.append(n)
    return tabs

tabs = []
for i in range(9):
    xml = dump(f"step{i}")
    ns = nodes(xml)
    texts = [(n["text"] or n["desc"]) for n in ns if (n["text"] or n["desc"])]
    print(f"-- step {i} labels: {texts[:12]}", flush=True)
    shot(f"0{i}_step{i}.png")
    tabs = bottom_candidates(ns)
    print(f"-- step {i} bottom candidates: {len(tabs)}", flush=True)
    if len(tabs) >= 3:
        break
    hit = None
    for n in ns:
        lab = (n["text"] or n["desc"]).strip()
        if not lab or BLOCK.search(lab) or len(lab) > 60:
            continue
        if AFFIRM.search(lab):
            hit = n
            break
    if not hit:
        print("-- no advance button found, stopping walk", flush=True)
        break
    cx, cy = (hit["x1"] + hit["x2"]) // 2, (hit["y1"] + hit["y2"]) // 2
    print(f"-- tapping '{hit['text'] or hit['desc']}' at {cx},{cy}", flush=True)
    tap(cx, cy)
    time.sleep(5)

shot("02_after_onboarding.png")

print("-- bottom clickable candidates:", [(n["x1"], n["x2"], n["y1"], n["y2"], n["text"] or n["desc"]) for n in tabs], flush=True)

if len(tabs) < 3:
    print("-- fallback to fixed 5-slot bottom bar", flush=True)
    y = int(H * 0.945)
    tabs = [dict(x1=int(W * i / 5), x2=int(W * (i + 1) / 5), y1=y, y2=y, text=f"slot{i}", desc="") for i in range(5)]

# start recording, then tour the tabs
sh("adb shell rm -f /sdcard/preview.mp4")
subprocess.Popen("adb shell screenrecord --bit-rate 6000000 --time-limit 120 /sdcard/preview.mp4", shell=True)
time.sleep(3)

for i, n in enumerate(tabs, start=1):
    cx, cy = (n["x1"] + n["x2"]) // 2, (n["y1"] + n["y2"]) // 2
    print(f"-- tap tab {i} at {cx},{cy}", flush=True)
    tap(cx, cy)
    time.sleep(5)
    shot(f"1{i}_tab{i}.png")
    xml = dump(f"tab{i}")
    lab = [(x["text"] or x["desc"]) for x in nodes(xml) if (x["text"] or x["desc"])]
    print(f"-- tab {i} labels: {lab[:25]}", flush=True)
    time.sleep(2)

sh("adb shell pkill -INT screenrecord || adb shell killall -INT screenrecord")
time.sleep(4)
sh("adb pull /sdcard/preview.mp4 out/preview.mp4")
print("video:", sh("ls -l out/preview.mp4"), flush=True)
