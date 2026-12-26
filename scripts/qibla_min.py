# Minimal Qibla panel check: launch, open the panel, one screenshot, crash buffer.
# No screenrecord and no extra taps: the recorder is what starves this emulator into ANR.
import re, subprocess, time, os
OUT = "out"; os.makedirs(OUT, exist_ok=True)
DIR = "/data/user/0/com.kami.prayers/shared_prefs"; PP = DIR + "/prayer_times_prefs.xml"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1" % tag)
    p = 'out/ui_%s.xml' % tag
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"', x)
def prefs():
    xml = ("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
           "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
           "    <int name=\"key_calc_method\" value=\"1\" />\n"
           "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
    open('/tmp/pw.xml', 'w', encoding='utf-8').write(xml)
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh("adb shell mkdir -p " + DIR)
    sh('adb shell "cp /sdcard/pw.xml %s"' % PP)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s" % PP)
    sh("adb shell chmod 660 " + PP)
    g = "/data/user/0/com.kami.prayers/shared_prefs/kami_glass_access_setup.xml"
    xml2 = ("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
            "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    open('/tmp/gw.xml', 'w', encoding='utf-8').write(xml2)
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh('adb shell "cp /sdcard/gw.xml %s"' % g)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s" % g)
    sh("adb shell chmod 660 " + g)
def clear_anr(tag, rounds=6):
    for k in range(rounds):
        x = dump("%s%d" % (tag, k)); t = texts(x)
        if not any("responding" in s for s in t):
            return True
        hit = None
        for m in re.finditer(r'<node [^>]*text="(?:Wait|انتظار)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
            a, b, c, d = map(int, m.groups()); hit = ((a + c) // 2, (b + d) // 2); break
        print("  dialog up (%s), tap %s" % (tag, hit), flush=True)
        if hit: sh("adb shell input tap %d %d" % hit)
        time.sleep(6)
    return False
sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip() == "1": break
    time.sleep(3)
print("boot completed", flush=True)
time.sleep(5)
sh("adb shell input keyevent 224"); sh("adb shell wm dismiss-keyguard")
prefs()
act = sh("adb shell cmd package resolve-activity --brief com.kami.prayers 2>/dev/null | tail -1").strip()
print("activity:", act, flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(1)
sh("adb shell am start -W -n " + act)
ok = False
for i in range(24):
    time.sleep(4); t = texts(dump("n%d" % i))
    if any(("الفجر" in s) or ("الظهر" in s) for s in t): ok = True; break
    if any("responding" in s for s in t):
        print("  dialog during launch, clearing", flush=True)
        clear_anr("launch%d" % i, rounds=2)
print("APP READY:", ok, flush=True)
if not ok:
    sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
    sh("adb logcat -d -t 400 > out/log.txt 2>/dev/null")
    sh("adb exec-out screencap -p > out/notready.png")
    raise SystemExit(1)
clear_anr("pre")
sh("adb exec-out screencap -p > out/header.png")
x = dump("hdr")
btn = None
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if m.group(1) in ("القبلة", "Qibla"):
        a, b, c, d = map(int, m.groups()[1:]); btn = ((a + c) // 2, (b + d) // 2); break
if btn is None: btn = (975, 244)
print("kaaba button at", btn, flush=True)
sh("adb shell input tap %d %d" % btn)
time.sleep(10)
clear_anr("open")
sh("adb exec-out screencap -p > out/qibla_open.png")
t = texts(dump("final"))
print("PANEL OPEN:", any("بوصلة القبلة" in s for s in t), flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
sh("adb logcat -d -t 400 > out/log.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
