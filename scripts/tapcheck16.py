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
notes.append("after setup: %d nodes" % len(nodes(dump("a0"))))

# ---- place the 4x1 tracker widget on the home screen
sh("adb shell input keyevent 3"); time.sleep(3)
sh("adb shell input swipe 540 1500 540 1500 1300"); time.sleep(4)
xml = dump("h1"); n1 = summary("h1", xml); shot("h1_home_menu")
notes.append("home menu: %s" % "; ".join((x["desc"] or x["text"])[:20] for x in n1 if (x["text"] or x["desc"]))[:200])

w = find(n1, "الودجات", "Widgets", "ودجات")
if w:
    tap(w, 4)
else:
    sh("adb shell input keyevent 4"); time.sleep(2)
xml = dump("h2"); n2 = summary("h2", xml); shot("h2_widget_picker")
notes.append("picker: %d nodes" % len(n2))

# find the app in the picker (scroll until it shows)
target = None
for i in range(6):
    ns = nodes(xml)
    target = find(ns, "سراج", "متتبع الصلوات", "Kami")
    if target:
        break
    sh("adb shell input swipe 540 1600 540 700 300"); time.sleep(2)
    xml = dump("h2_%d" % i); summary("h2_%d" % i, xml); shot("h2_%d" % i)
if target:
    notes.append("picker entry %s at %d,%d" % ((target["desc"] or target["text"])[:24], target["cx"], target["cy"]))
    tap(target, 4)
else:
    notes.append("app not found in the widget picker")

xml = dump("h3"); n3 = summary("h3", xml); shot("h3_widget_list")
notes.append("widget list: %s" % "; ".join((x["desc"] or x["text"])[:18] for x in n3 if (x["text"] or x["desc"]))[:200])

# long-press the first preview and drag it onto the home screen
prev = [x for x in n3 if x["clickable"] or x["desc"]]
if prev:
    p = prev[0]
    notes.append("preview at %d,%d" % (p["cx"], p["cy"]))
    sh("adb shell input swipe %d %d %d %d 2200" % (p["cx"], p["cy"], 540, 1000))
    time.sleep(5)
xml = dump("h4"); n4 = summary("h4", xml); shot("h4_after_drag")
notes.append("after drag: %s" % "; ".join((x["desc"] or x["text"])[:18] for x in n4 if (x["text"] or x["desc"]))[:200])

# if a configure screen or an add dialog is up, capture and confirm
for label in ("إضافة", "Add", "تم", "Done", "موافق", "OK"):
    n = find(n4, label)
    if n:
        tap(n, 3); notes.append("tapped %s" % label); break
sh("adb shell input keyevent 3"); time.sleep(3)
xml = dump("h5"); n5 = summary("h5", xml); shot("h5_home_widget")
notes.append("home after placement: %d nodes" % len(n5))

open("%s/notes.txt" % OUT, "w", encoding="utf-8").write("\n".join(notes) + "\n")
open("%s/log.txt" % OUT, "w").write(sh("adb logcat -d | grep -iE 'FATAL|AppWidget|kami' | tail -60"))
print("\n".join(notes))
print("DONE")
