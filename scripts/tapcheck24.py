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
        if "isn't responding" in xml or ("Close app" in xml and "Wait" in xml):
            w = find(nodes(xml), "Wait", "انتظار")
            if w:
                tap(w, 3)
            else:
                sh("adb shell input tap 540 1359"); time.sleep(2)
            continue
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

time.sleep(20)
# seed the app's own state so the align screen can be reached without the system picker
sh("adb root"); time.sleep(3)
sh("adb shell setenforce 0")
sh("adb push scripts/testpic.png /data/local/tmp/testpic.png")
sh("adb shell 'mkdir -p /data/data/com.kami.prayers/files'")
sh("adb shell 'cp /data/local/tmp/testpic.png /data/data/com.kami.prayers/files/glass_source.img'")
sh("adb shell 'mkdir -p /data/data/com.kami.prayers/shared_prefs'")
open("/tmp/glass_mode.xml","w",encoding="utf-8").write(
  "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
  "    <string name=\"picture_file\">/data/data/com.kami.prayers/files/glass_source.img</string>\n"
  "    <string name=\"picture\">seeded</string>\n"
  "    <string name=\"mode\">dynamic</string>\n</map>\n")
sh("adb push /tmp/glass_mode.xml /data/local/tmp/glass_mode.xml")
sh("adb shell 'cp /data/local/tmp/glass_mode.xml /data/data/com.kami.prayers/shared_prefs/kami_glass_mode.xml'")
sh("adb shell 'chown -R $(stat -c %u:%g /data/data/com.kami.prayers) /data/data/com.kami.prayers/files /data/data/com.kami.prayers/shared_prefs'")
notes.append("seeded: %s" % sh("adb shell 'ls -l /data/data/com.kami.prayers/files /data/data/com.kami.prayers/shared_prefs'").replace("\n"," | ")[:200])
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


# ---- settings: the glass card, its source line, and the picture picker
clear_gate("g2")
close_dialog()
sh("adb shell input tap 90 2224"); time.sleep(5)
xml = dump("s0"); ns = summary("s0", xml); shot("s0_settings")
app = find(ns, "المظهر واللغة")
if app:
    sh("adb shell input tap %d %d" % (app["cx"], app["cy"])); time.sleep(4)
    xml = dump("s0b"); ns = summary("s0b", xml); shot("s0b_appearance")
found = False
for i in range(20):
    row_n = find(ns, "وضع الزجاج")
    if row_n:
        found = True
        notes.append("glass card visible at scroll %d y=%d" % (i, row_n["cy"]))
        head_n = find(ns, "اعدادات الويدجيتس", "إعدادات الويدجيتس")
        if head_n:
            notes.append("header y=%d -> card is %s it" % (head_n["cy"], "BELOW" if row_n["cy"] > head_n["cy"] else "ABOVE"))
        shot("s_row")
        break
    sh("adb shell input swipe 540 1800 540 600 250"); time.sleep(2)
    xml = dump("s%d" % (i+1)); ns = summary("s%d" % (i+1), xml)
if not found:
    shot("s_last")
    notes.append("glass card not seen after 20 scrolls")
src_line = find(ns, "المصدر:")
notes.append("source line: %s" % ((src_line["desc"] or src_line["text"]) if src_line else "NOT FOUND"))
notes.append("mode subtitle: %s" % "; ".join((x["desc"] or x["text"]) for x in ns if ("ثابت —" in (x["text"] or "") or "متحرك —" in (x["text"] or "")))[:120])

# the align screen, straight from the card
align = find(ns, "ضبط الصورة")
for k in range(8):
    if align:
        break
    sh("adb shell input swipe 540 1900 540 1200 250"); time.sleep(2)
    xml = dump("al%d" % k); ns = summary("al%d" % k, xml); shot("card_%d" % k)
    align = find(ns, "ضبط الصورة")
if align:
    notes.append("align button at %d,%d" % (align["cx"], align["cy"]))
    tap(align, 6)
    xml = dump("al1"); ns = summary("al1", xml); shot("al1_align")
    notes.append("align screen nodes: %s" % "; ".join((x["desc"] or x["text"])[:26] for x in ns if (x["text"] or x["desc"]))[:240])
    sh("adb shell input swipe 540 1150 430 1000 400"); time.sleep(2)
    shot("al2_dragged")
    xml = dump("al2"); ns = summary("al2", xml)
    done = find(ns, "ثبّت الزجاج", "تمام")
    if done:
        tap(done, 6)
        xml = dump("al3"); ns = summary("al3", xml); shot("al3_after_confirm")
        notes.append("after confirm: %s" % "; ".join((x["desc"] or x["text"])[:24] for x in ns if (x["text"] or x["desc"]))[:240])
    else:
        notes.append("confirm NOT FOUND: %s" % "; ".join((x["desc"] or x["text"])[:24] for x in ns if (x["text"] or x["desc"]))[:200])
else:
    notes.append("align button NOT FOUND on the card")
open("%s/crash.txt" % OUT, "w", encoding="utf-8", errors="replace").write(
    sh("adb logcat -d -b crash") + "\n===== grep =====\n" + sh("adb logcat -d | grep -A40 'FATAL EXCEPTION' | head -100"))
open("%s/notes.txt" % OUT, "w", encoding="utf-8").write("\n".join(notes) + "\n")
print("\n".join(notes))
print("DONE")
