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
        out.append(dict(x=(x1+x2)//2, y=(y1+y2)//2,
                        text=((t.group(1) if t else "") or (d.group(1) if d else ""))))
    return out

def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]):
            return n
    return None

def tap(n, why):
    print(f"-- tap [{why}] '{n['text']}' at {n['x']},{n['y']}", flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}")

def shot(name):
    sh(f"adb exec-out screencap -p > {OUT}/{name}.png")

print("== update flow start", flush=True)
xml = dump("a_update_screen")
ns = nodes(xml)
print("labels:", [n["text"][:40] for n in ns if n["text"]], flush=True)

b = find(ns, "التحقق من وجود تحديث")
if b:
    tap(b, "check")
    time.sleep(12)
    shot("21_after_check")
    ns = nodes(dump("b_after_check"))
    print("labels:", [n["text"][:40] for n in ns if n["text"]], flush=True)
    if find(ns, "تحديث متاح"):
        print("RESULT: check=OK found-update", flush=True)
        inst = find(ns, "تحديث الآن")
        if inst:
            tap(inst, "install-now")
            ok = False
            for i in range(18):
                time.sleep(10)
                shot(f"22_download_{i:02d}")
                ns = nodes(dump(f"c_dl_{i:02d}"))
                labels = [n["text"] for n in ns if n["text"]]
                print(i, "labels:", [x[:30] for x in labels][:12], flush=True)
                pkg = find(ns, r"^(Update|تحديث|Install|تثبيت)$")
                if pkg:
                    tap(pkg, "installer-confirm")
                    ok = True
                    break
                if find(ns, "فشل|تعذر"):
                    print("RESULT: download=FAILED", flush=True)
                    break
            time.sleep(20)
            shot("23_after_install")
            ns = nodes(dump("d_after_install"))
            print("labels:", [n["text"][:40] for n in ns if n["text"]], flush=True)
            for pat in ("Done|تم|Open|فتح"):
                n = find(ns, pat)
                if n:
                    tap(n, "close-installer")
                    break
        else:
            print("RESULT: no install button", flush=True)
    elif find(ns, "أحدث إصدار"):
        print("RESULT: check=OK but says up to date (version.json not newer?)", flush=True)
    else:
        print("RESULT: check=NO-ANSWER", flush=True)
else:
    print("RESULT: check button not found", flush=True)
print("== update flow end", flush=True)
