# Multi-base delta verification on one emulator: for each base build, install it, let the app
# take the delta from the test feed, then pull the installed APK and compare its sha256 with
# the target build. That proves the delta reconstructed the exact target on the device.
import re, subprocess, time, os, sys
OUT = "out"; os.makedirs(OUT, exist_ok=True)
TARGET_SHA = sys.argv[1]
TARGET_CODE = sys.argv[2] if len(sys.argv) > 2 else "21"
BASES = [
    ("1.0.14", "test/base-1.0.14.apk"),
    ("1.0.18", "https://raw.githubusercontent.com/unavailable0m-dev/kami-prayers-update/main/kami-prayers-1.0.18.apk"),
    ("1.0.19", "https://raw.githubusercontent.com/unavailable0m-dev/kami-prayers-update/main/kami-prayers-1.0.19.apk"),
]
DIR = "/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/ui.xml %s/ui_%s.xml >/dev/null 2>&1" % (OUT, tag))
    p = "%s/ui_%s.xml" % (OUT, tag)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out = []
    for m in re.finditer(r"<node[^>]*>", xml):
        s = m.group(0); b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1, y1, x2, y2 = map(int, b.groups()); t = re.search(r'\btext="([^"]*)"', s)
        out.append(dict(x=(x1 + x2) // 2, y=(y1 + y2) // 2, text=(t.group(1) if t else "")))
    return out
def exact(ns, t):
    for n in ns:
        if n["text"] == t: return n
    return None
def find(ns, pat):
    for n in ns:
        if n["text"] and re.search(pat, n["text"]): return n
    return None
def tap(n):
    sh("adb shell input tap %d %d" % (n["x"], n["y"])); time.sleep(2)
def prefs():
    open('/tmp/pw.xml', 'w', encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/prayer_times_prefs.xml" % DIR)
    sh("adb shell chmod 660 %s/prayer_times_prefs.xml" % DIR)
def installed_sha():
    p = sh("adb shell pm path com.kami.prayers").strip()
    if "package:" not in p: return "", ""
    path = p.split("package:")[1].split("\n")[0].strip()
    sh("adb pull %s /tmp/installed.apk >/dev/null 2>&1" % path)
    h = sh("sha256sum /tmp/installed.apk").split()[0] if os.path.exists("/tmp/installed.apk") else ""
    return h, path

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip() == "1": break
    time.sleep(3)
print("boot completed", flush=True)
sh("adb shell settings put global hide_error_dialogs 0")
time.sleep(20)
# the AOSP launcher ANRs on this emulator and its dialog eats the taps: get rid of it
print("launcher stop:", sh("adb shell am force-stop com.android.launcher3").strip()[:80], flush=True)
results = []
for ver, src in BASES:
    print("\n===== base %s" % ver, flush=True)
    sh("adb uninstall com.kami.prayers >/dev/null 2>&1")
    if src.startswith("http"):
        sh("curl -sL -o /tmp/base.apk '%s'" % src)
        local = "/tmp/base.apk"
    else:
        local = src
    print(sh("adb install -r -g %s 2>&1" % local).strip()[-120:], flush=True)
    sh("adb shell pm disable-user --user 0 com.kami.prayers/com.example.notification.PrayerLiveUpdateService >/dev/null 2>&1")
    sh("adb shell pm disable --user 0 com.kami.prayers/com.example.notification.PrayerLiveUpdateService >/dev/null 2>&1")
    sh("adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow >/dev/null 2>&1")
    prefs()
    code = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
    print("installed:", code, flush=True)
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(1)
    sh("adb shell am start -W -n com.kami.prayers/com.kami.updater.UpdateActivity --ez auto true >/dev/null 2>&1")
    ns = None; btn = None; offered = ""
    for i in range(16):
        time.sleep(4); ns = nodes(dump("b%s_%d" % (ver, i)))
        btn = exact(ns, "تحديث الآن")
        if btn: break
        if find(ns, "لديك أحدث إصدار"): break
        if find(ns, "responding"):
            w = exact(ns, "Wait") or exact(ns, "انتظار")
            print("  dialog up, answering Wait and re-opening the update screen", flush=True)
            if w: tap(w)
            time.sleep(2)
            sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity --ez auto true >/dev/null 2>&1")
            continue
    if not btn:
        print("  no update offered; screen:", [n['text'][:30] for n in (ns or []) if n['text']][:6], flush=True)
        results.append((ver, "NO UPDATE OFFERED", "", "")); continue
    for n in (ns or []):
        if n["text"] and "ميجابايت" in n["text"]: offered = n["text"]
    print("  offer line:", offered, flush=True)
    tap(btn)
    state = None
    for i in range(40):
        time.sleep(3); ns = nodes(dump("p%s_%d" % (ver, i)))
        if find(ns, "التحديث الصغير غير متاح"):
            state = "full-offer"; break
        if find(ns, "responding"):
            w = exact(ns, "Wait") or exact(ns, "انتظار")
            if w: tap(w)
        inst = exact(ns, "تحديث") or exact(ns, "Update") or exact(ns, "تثبيت") or exact(ns, "Install")
        if find(ns, "Do you want to update") and inst:
            print("  installer dialog, tapping install", flush=True)
            tap(inst); state = "installing"; break
        if find(ns, "تم تجهيز التحديث"):
            print("  app says the update is prepared", flush=True)
    print("  state:", state, flush=True)
    ok = False
    for i in range(30):
        time.sleep(3)
        code2 = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
        if ("versionCode=%s" % TARGET_CODE) in code2:
            ok = True; break
    h, path = installed_sha()
    print("  installed versionCode:", code2, "sha256:", h, flush=True)
    print("  target sha256:", TARGET_SHA, "match:", h == TARGET_SHA, flush=True)
    sh("adb exec-out screencap -p > %s/after_%s.png" % (OUT, ver.replace('.', '_')))
    results.append((ver, state, offered, "MATCH" if h == TARGET_SHA else ("updated-but-sha-mismatch" if ok else "not-updated")))
print("\n===== SUMMARY", flush=True)
for r in results: print("  base %s | state %s | offered %s | %s" % r, flush=True)
print("DONE", flush=True)
