import subprocess, time, os, re, sys

OUT = "out"
os.makedirs(OUT, exist_ok=True)
DIR = "/data/user/0/com.kami.prayers/shared_prefs"
PKG = "com.kami.prayers"

def sh(c):
    return subprocess.run(c, shell=True, text=True, capture_output=True).stdout

def dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml >/dev/null 2>&1" % (OUT, n))
    p = "%s/%s.xml" % (OUT, n)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

def shot(n):
    sh("adb exec-out screencap -p > %s/%s.png" % (OUT, n))

def focus():
    return sh("adb shell dumpsys window | grep -E 'mCurrentFocus|mFocusedApp' | head -2")

NODE = re.compile(r'<node [^>]*/?>')

def nodes(xml):
    out = []
    for m in NODE.finditer(xml):
        s = m.group(0)
        def attr(k):
            mm = re.search(k + r'="([^"]*)"', s)
            return mm.group(1) if mm else ""
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b:
            continue
        x1, y1, x2, y2 = map(int, b.groups())
        out.append(dict(text=attr("text"), desc=attr("content-desc"), cls=attr("class"),
                        clickable=attr("clickable") == "true",
                        cx=(x1 + x2) // 2, cy=(y1 + y2) // 2,
                        x1=x1, y1=y1, x2=x2, y2=y2))
    return out

def fingerprint(xml):
    ns = nodes(xml)
    return sorted(set((n["desc"] or "") + "|" + (n["text"] or "") for n in ns if n["text"] or n["desc"]))

def summary(name, xml):
    ns = nodes(xml)
    with open("%s/%s.nodes.txt" % (OUT, name), "w", encoding="utf-8") as f:
        for n in ns:
            if n["text"] or n["desc"] or n["clickable"]:
                f.write("%-4s [%4d,%4d][%4d,%4d] %-42s %s\n" % (
                    "CLK" if n["clickable"] else "-", n["x1"], n["y1"], n["x2"], n["y2"],
                    (n["desc"] or n["text"])[:42], n["cls"].split(".")[-1]))
    return ns

def find(ns, *words):
    for n in ns:
        hay = (n["desc"] or "") + " " + (n["text"] or "")
        if any(w in hay for w in words):
            return n
    return None

def tap(n):
    sh("adb shell input tap %d %d" % (n["cx"], n["cy"]))
    time.sleep(3)

def clear_gate(tag):
    """Dismiss the widget-glass explainer or an ANR dialog if either is on screen."""
    for i in range(6):
        f = focus()
        xml = dump("%s_gate%d" % (tag, i))
        ns = nodes(xml)
        anr = [n for n in ns if "isn't responding" in (n["text"] or "") or "لم يستجب" in (n["text"] or "")]
        if anr:
            w = find(ns, "Wait", "انتظار")
            if w:
                tap(w)
                continue
        cont = find(ns, "المتابعة بدون الصلاحية")
        if cont:
            open("%s/%s_gate.txt" % (OUT, tag), "w").write("tapped continue-without-permission at %d,%d\n" % (cont["cx"], cont["cy"]))
            tap(cont)
            continue
        if PKG in f and "WidgetGlassAccess" not in f:
            return True
        # not ours and not a known dialog: relaunch
        sh("adb shell am start -n %s/com.example.MainActivity" % PKG)
        time.sleep(6)
    return PKG in focus()

def prefs():
    open('/tmp/pw.xml', 'w', encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)

def tap_tab(word, fallback, tag):
    xml = dump(tag + "_pre")
    ns = nodes(xml)
    n = find(ns, word)
    if n and n["y1"] > 1800:
        tap(n)
        return "label %s at %d,%d" % (word, n["cx"], n["cy"])
    sh("adb shell input tap %d %d" % fallback)
    time.sleep(3)
    return "fallback %d,%d" % fallback

def counter_text(ns):
    """the biggest number on screen: the tasbih count"""
    best = None
    for n in ns:
        t = (n["text"] or "").strip()
        if re.fullmatch(r"[0-9\u0660-\u0669]{1,6}", t):
            if best is None or len(t) > len(best[1]):
                best = (n, t)
    return best[1] if best else None

def walk_setup(tag):
    """Advance the first-run setup wizard until the app's own screen appears."""
    log = []
    for i in range(14):
        xml = dump("%s_w%d" % (tag, i))
        ns = nodes(xml)
        for label in ("تأكيد المدينة المحفوظة", "Umm Al-Qura", "اختيار المدينة",
                      "اختيار طريقة الحساب", "تأكيد وفتح التطبيق", "تأكيد"):
            n = find(ns, label)
            if n:
                tap(n)
                log.append("tapped %s at %d,%d" % (label, n["cx"], n["cy"]))
                break
        else:
            log.append("wizard done after %d steps (no control on screen)" % i)
            break
    return log

notes = []
sh("adb shell am force-stop " + PKG)
sh("adb shell am start -n %s/com.example.MainActivity" % PKG)
time.sleep(18)
ok = clear_gate("g0")
notes.append("gate cleared: %s" % ok)
notes += walk_setup("s")
xml = dump("a0"); ns = summary("a0", xml); shot("p0_prayer")
open("%s/focus0.txt" % OUT, "w").write(focus())

open("%s/nav.txt" % OUT, "w").write("\n".join(
    "%s [%4d,%4d][%4d,%4d] %s" % ("CLK" if n["clickable"] else "-", n["x1"], n["y1"], n["x2"], n["y2"],
                                  (n["desc"] or n["text"])[:40]) for n in ns if n["y1"] > 1850 or n["clickable"]))

# ---- Qibla tab (the offline mushaf)
notes.append("qibla tab: " + tap_tab("القبلة", (665, 2224), "q"))
time.sleep(3)
clear_gate("g1")
xml = dump("q1"); ns = summary("q1", xml); shot("q1_qibla")
rows = [n for n in ns if n["clickable"] and 200 < n["y1"] and n["y2"] < 2050]
if rows:
    r = rows[0]
    notes.append("first row at %d,%d (%s)" % (r["cx"], r["cy"], (r["desc"] or r["text"])[:30]))
    tap(r)
else:
    notes.append("no clickable row found, tapping 540,420")
    sh("adb shell input tap 540 420"); time.sleep(3)
time.sleep(3)
xml = dump("q2"); ns = summary("q2", xml); shot("q2_after_row")
sh("adb shell input swipe 540 1500 540 800 250"); time.sleep(3)
xml = dump("q3"); ns = summary("q3", xml); shot("q3_scrolled")

# ---- Tasbih tab
notes.append("tasbih tab: " + tap_tab("المسبحة", (401, 2224), "t"))
time.sleep(3)
clear_gate("g2")
xml = dump("t1"); ns = summary("t1", xml); shot("t1_tasbih")
before = counter_text(ns)
notes.append("counter before taps: %s" % before)
for i in range(3):
    sh("adb shell input tap 540 1250"); time.sleep(2)
xml = dump("t2"); ns = summary("t2", xml); shot("t2_after_taps")
after = counter_text(ns)
notes.append("counter after 3 taps at 540,1250: %s" % after)
# try the centre of the biggest clickable node in the middle of the screen
mid = [n for n in ns if n["clickable"] and 400 < n["cy"] < 1900]
if mid:
    n = max(mid, key=lambda n: (n["x2"] - n["x1"]) * (n["y2"] - n["y1"]))
    notes.append("biggest mid clickable %d,%d [%d,%d][%d,%d]" % (n["cx"], n["cy"], n["x1"], n["y1"], n["x2"], n["y2"]))
    tap(n); tap(n); tap(n)
    xml = dump("t3"); ns = summary("t3", xml); shot("t3_after_node_taps")
    notes.append("counter after node taps: %s" % counter_text(ns))

fp = {}
for nm in ("a0", "q1", "q2", "q3", "t1", "t2", "t3"):
    p = "%s/%s.xml" % (OUT, nm)
    if os.path.exists(p):
        fp[nm] = fingerprint(open(p, encoding="utf-8", errors="replace").read())
for a, b in (("q1", "q2"), ("q2", "q3"), ("t1", "t2"), ("t2", "t3")):
    if a in fp and b in fp:
        added = [x for x in fp[b] if x not in fp[a]]
        gone = [x for x in fp[a] if x not in fp[b]]
        notes.append("%s -> %s: %d new strings, %d gone%s" % (
            a, b, len(added), len(gone), (" | new: " + "; ".join(added[:4])) if added else ""))
open("%s/notes.txt" % OUT, "w").write("\n".join(notes) + "\n")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime: |com.kami' | tail -120"))
print("\n".join(notes))
print("DONE")
