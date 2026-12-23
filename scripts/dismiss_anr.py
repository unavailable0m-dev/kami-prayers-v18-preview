import re, subprocess, time, sys, os
PHASE = sys.argv[1] if len(sys.argv) > 1 else "X"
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
anr_seen = False
for i in range(8):
    ns = nodes(dump(f"anr{i}"))
    labs = [n["text"] for n in ns if n["text"]]
    hit = next((n for n in ns if n["text"] in ("Wait", "انتظار")), None)
    print(f"{PHASE} anr{i}: {labs[:5]}", flush=True)
    if hit:
        anr_seen = True
        sh(f"adb shell input tap {hit['x']} {hit['y']}")
        time.sleep(8)
        continue
    if any("isn't responding" in t or "لا يستجيب" in t for t in labs):
        continue
    break
print(f"{PHASE}: ANR_DIALOG_SEEN={anr_seen}", flush=True)
sh(f"adb exec-out screencap -p > {OUT}/{PHASE}_after_dismiss.png")
