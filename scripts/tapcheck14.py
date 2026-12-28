import subprocess, time, os, re

OUT = "out"
os.makedirs(OUT, exist_ok=True)
PKG = "com.kami.prayers"

def sh(c):
    return subprocess.run(c, shell=True, text=True, capture_output=True).stdout

def raw_dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml" % (OUT, n))
    p = "%s/%s.xml" % (OUT, n)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

def dismiss(name):
    """Clear a system dialog (launcher ANR, glass explainer) before the real capture."""
    for i in range(4):
        xml = raw_dump("%s_d%d" % (name, i))
        if "Close app" in xml and "Wait" in xml:
            sh("adb shell input tap 540 1359"); time.sleep(2); continue
        if "المتابعة بدون الصلاحية" in xml:
            sh("adb shell input tap 540 1868"); time.sleep(2); continue
        return xml
    return raw_dump(name)

def dump(n):
    return dismiss(n)

def close_dialog():
    """Any app dialog on top (month calendar, city picker) blocks the tabs: close it first."""
    for i in range(3):
        xml = dump("cd%d" % i)
        ns = nodes(xml)
        n = find(ns, "إغلاق")
        if n:
            tap(n, 2); continue
        break

def _unused_dump(n):
    sh("adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/u.xml %s/%s.xml" % (OUT, n))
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
                        clickable=attr("clickable") == "true", enabled=attr("enabled") == "true",
                        cx=(x1 + x2) // 2, cy=(y1 + y2) // 2, x1=x1, y1=y1, x2=x2, y2=y2))
    return out

def summary(name, xml):
    ns = nodes(xml)
    with open("%s/%s.nodes.txt" % (OUT, name), "w", encoding="utf-8") as f:
        for n in ns:
            if n["text"] or n["desc"] or n["clickable"]:
                f.write("%-4s [%4d,%4d][%4d,%4d] %-46s %s\n" % (
                    "CLK" if n["clickable"] else "-", n["x1"], n["y1"], n["x2"], n["y2"],
                    (n["desc"] or n["text"])[:46], n["cls"].split(".")[-1]))
    return ns

def find(ns, *words):
    for n in ns:
        hay = (n["desc"] or "") + " " + (n["text"] or "")
        if any(w in hay for w in words):
            return n
    return None

def tap(n, wait=3):
    sh("adb shell input tap %d %d" % (n["cx"], n["cy"]))
    time.sleep(wait)

def fingerprint(xml):
    ns = nodes(xml)
    return sorted(set((n["desc"] or "") + "|" + (n["text"] or "") for n in ns if n["text"] or n["desc"]))

notes = []

def clear_gate(tag):
    for i in range(5):
        f = focus()
        xml = dump("%s_gate%d" % (tag, i))
        ns = nodes(xml)
        if [n for n in ns if "isn't responding" in (n["text"] or "")]:
            w = find(ns, "Wait", "انتظار")
            if w:
                tap(w)
                continue
        cont = find(ns, "المتابعة بدون الصلاحية")
        if cont:
            tap(cont)
            continue
        if PKG in f and "WidgetGlassAccess" not in f:
            return True
        sh("adb shell am start -n %s/com.example.MainActivity" % PKG)
        time.sleep(6)
    return PKG in focus()

def walk_setup(tag):
    """Dialog-aware: a dialog hides the wizard header, so the header decides the state."""
    for i in range(18):
        xml = dump("%s_w%d" % (tag, i))
        ns = nodes(xml)
        header = find(ns, "خلّينا نضبط المواقيت")
        if not header:
            n = find(ns, "Umm Al-Qura") or find(ns, "تأكيد المدينة المحفوظة")
            if n:
                tap(n); notes.append("dialog: tap %s" % (n["desc"] or n["text"])[:28]); continue
            sh("adb shell input keyevent 4"); time.sleep(2)
            notes.append("dialog: back"); continue
        if find(ns, "لسه مختارتش المدينة"):
            n = find(ns, "اختيار المدينة")
            if n:
                tap(n); notes.append("wizard: open city picker"); continue
        if find(ns, "لسه مختارتش طريقة الحساب"):
            n = find(ns, "اختيار طريقة الحساب")
            if n:
                tap(n); notes.append("wizard: open method picker"); continue
        cands = [x for x in ns if x["clickable"] and x["y1"] > 1200]
        if cands:
            b = max(cands, key=lambda x: x["y2"])
            tap(b, 6); notes.append("wizard: tap confirm at %d,%d" % (b["cx"], b["cy"])); continue
        notes.append("wizard: nothing to tap")
        return False
    notes.append("wizard did not finish in 18 steps")
    return False

sh("adb shell am force-stop com.google.android.apps.nexuslauncher")
sh("adb shell am force-stop " + PKG)
sh("adb shell am start -n %s/com.example.MainActivity" % PKG)
time.sleep(18)
notes.append("gate cleared: %s" % clear_gate("g0"))
walk_setup("s")
xml = dump("a0"); ns = summary("a0", xml); shot("p0_main")
open("%s/focus0.txt" % OUT, "w").write(focus())
open("%s/nav.txt" % OUT, "w", encoding="utf-8").write("\n".join(
    "%s [%4d,%4d][%4d,%4d] %s" % ("CLK" if n["clickable"] else "-", n["x1"], n["y1"], n["x2"], n["y2"],
                                  (n["desc"] or n["text"])[:40]) for n in ns if n["y1"] > 1850 or n["clickable"]))

# ---- mushaf tab (the QIBLA slot, third of four)
clear_gate("g1")
n = find(ns, "المصحف", "القرآن", "القبلة")
if n and n["y1"] > 1900:
    tap(n); notes.append("mushaf tab by label %d,%d" % (n["cx"], n["cy"]))
else:
    sh("adb shell input tap 675 2224"); time.sleep(4); notes.append("mushaf tab at 675,2224")
xml = dump("q1"); ns = summary("q1", xml); shot("q1_mushaf")
notes.append("mushaf: %d nodes, surah rows: %d" % (len(ns), len([x for x in ns if "سُورَةُ" in (x["text"] or "")])))
rows = [x for x in ns if x["clickable"] and 250 < x["y1"] and x["y2"] < 2050]
if rows:
    r = rows[0]
    notes.append("tap row %d,%d [%d,%d][%d,%d]" % (r["cx"], r["cy"], r["x1"], r["y1"], r["x2"], r["y2"]))
    tap(r, 4)
else:
    sh("adb shell input tap 540 420"); time.sleep(4); notes.append("no row: tapped 540,420")
xml = dump("q2"); ns = summary("q2", xml); shot("q2_after_row")
sh("adb shell input swipe 540 1600 540 800 250"); time.sleep(3)
xml = dump("q3"); ns = summary("q3", xml); shot("q3_scrolled")

# ---- dhikr tab (second of four)
clear_gate("g2")
close_dialog()
n = find(ns, "المسبحة", "تسبيح", "ذِكر", "الذكر")
if n and n["y1"] > 1900:
    tap(n); notes.append("dhikr tab by label %d,%d" % (n["cx"], n["cy"]))
else:
    sh("adb shell input tap 405 2224"); time.sleep(4); notes.append("dhikr tab at 405,2224")
xml = dump("t1"); ns = summary("t1", xml); shot("t1_dhikr")
big = [x for x in ns if x["clickable"] and 300 < x["cy"] < 2000]
if big:
    b = max(big, key=lambda x: (x["x2"] - x["x1"]) * (x["y2"] - x["y1"]))
    notes.append("counter candidate %d,%d [%d,%d][%d,%d]" % (b["cx"], b["cy"], b["x1"], b["y1"], b["x2"], b["y2"]))
    for i in range(3):
        sh("adb shell input tap %d %d" % (b["cx"], b["cy"])); time.sleep(2)
else:
    for i in range(3):
        sh("adb shell input tap 540 1250"); time.sleep(2)
    notes.append("no candidate: tapped 540,1250 x3")
xml = dump("t2"); ns = summary("t2", xml); shot("t2_after_taps")
open("%s/crash.txt" % OUT, "w", encoding="utf-8", errors="replace").write(
    sh("adb logcat -d -b crash") + "\n===== grep =====\n" + sh("adb logcat -d | grep -A60 'FATAL EXCEPTION' | head -140"))

# ---- the Kaaba button (48dp circle beside the nav bar, bottom-left): does the Qibla panel open?
close_dialog()
sh("adb shell input tap 78 2190"); time.sleep(4)
xml = dump("k1"); nk = summary("k1", xml); shot("k1_qibla_panel")
notes.append("after kaaba tap: %d nodes" % len(nk))
for l in [x for x in nk if x["text"] or x["desc"]][:6]:
    notes.append("  k1: %s" % ((l["desc"] or l["text"])[:40]))
sh("adb shell input tap 540 1300"); time.sleep(3)
xml = dump("k2"); summary("k2", xml); shot("k2_qibla_tap")
notes.append("after panel tap: %d nodes" % len(nodes(xml)))

# ---- the supplications tab (fifth of five now)
n = find(ns, "الأذكار", "الأدعية", "الدعاء")
if n and n["y1"] > 1900:
    tap(n, 4); notes.append("adhkar tab by label %d,%d" % (n["cx"], n["cy"]))
else:
    sh("adb shell input tap 756 2224"); time.sleep(4); notes.append("adhkar tab at 756,2224")
xml = dump("a1"); summary("a1", xml); shot("a1_adhkar")
notes.append("adhkar page: %d nodes" % len(nodes(xml)))

# the floating switcher sits at the top centre (24dp sides, 8dp down, 48dp tall)
for nm, (px, py) in (("t4_leftpill", (405, 84)), ("t5_rightpill", (675, 84))):
    sh("adb shell input tap %d %d" % (px, py)); time.sleep(3)
    xml = dump(nm); summary(nm, xml); shot(nm)
notes.append("pill taps at 405,84 and 675,84 done")

# switcher pills at the top of the dhikr page
pills = [x for x in ns if x["clickable"] and x["y1"] < 500]
if pills:
    p = min(pills, key=lambda x: x["x1"])
    notes.append("left pill at %d,%d [%d,%d][%d,%d]" % (p["cx"], p["cy"], p["x1"], p["y1"], p["x2"], p["y2"]))
    tap(p, 4)
    xml = dump("t3"); ns = summary("t3", xml); shot("t3_after_pill")
else:
    notes.append("no clickable node above y=500 (switcher not in the dump)")

fp = {}
for nm in ("a0", "q1", "q2", "q3", "t1", "t2", "t3"):
    p = "%s/%s.xml" % (OUT, nm)
    if os.path.exists(p):
        fp[nm] = fingerprint(open(p, encoding="utf-8", errors="replace").read())
for a, b in (("q1", "q2"), ("q2", "q3"), ("t1", "t2"), ("t2", "t3")):
    if a in fp and b in fp:
        added = [x for x in fp[b] if x not in fp[a]]
        gone = [x for x in fp[a] if x not in fp[b]]
        notes.append("%s -> %s: %d new, %d gone%s" % (a, b, len(added), len(gone),
                                                      (" | new: " + "; ".join(added[:5])) if added else ""))
open("%s/notes.txt" % OUT, "w", encoding="utf-8").write("\n".join(notes) + "\n")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AndroidRuntime: E|kami.*(Exception|Error)' | tail -60"))
print("\n".join(notes))
print("DONE")
