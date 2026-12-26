# Minimal Qibla panel check (v2): hide system error dialogs, settle, launch, tap the Kaaba
# button, one screenshot, then read the app's crash buffer. No recorder, few dumps: this
# emulator starves under load and the ANR dialogs were stealing the taps.
import re, subprocess, time, os
OUT = "out"; os.makedirs(OUT, exist_ok=True)
DIR = "/data/user/0/com.kami.prayers/shared_prefs"; PP = DIR + "/prayer_times_prefs.xml"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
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
    g = DIR + "/kami_glass_access_setup.xml"
    open('/tmp/gw.xml', 'w', encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
    sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
    sh('adb shell "cp /sdcard/gw.xml %s"' % g)
    sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s" % g)
    sh("adb shell chmod 660 " + g)
def focus(): return sh("adb shell dumpsys window 2>/dev/null | grep -m1 mCurrentFocus").strip()
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1" % tag)
    p = 'out/ui_%s.xml' % tag
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"', x)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip() == "1": break
    time.sleep(3)
print("boot completed", flush=True)
sh("adb shell settings put global hide_error_dialogs 1")
sh("adb shell input keyevent 224"); sh("adb shell wm dismiss-keyguard")
print("settling 40s so the launcher stops competing", flush=True)
time.sleep(40)
prefs()
act = sh("adb shell cmd package resolve-activity --brief com.kami.prayers 2>/dev/null | tail -1").strip()
print("activity:", act, flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
print(sh("adb shell am start -W -n " + act).replace(chr(10), " | ")[:300], flush=True)
# wait for the app's own UI, not just focus: the first frame can still be black
ready = False; x = ""
for i in range(14):
    time.sleep(4); x = dump("n%d" % i); t = texts(x)
    if any(("الفجر" in s) or ("الظهر" in s) or ("المغرب" in s) for s in t):
        ready = True; break
    print("  focus:", focus(), "texts:", t[:4], flush=True)
print("APP READY:", ready, flush=True)
sh("adb exec-out screencap -p > out/header.png")
if not ready:
    sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
    sh("adb logcat -d -t 400 > out/log.txt 2>/dev/null")
    sh("adb exec-out screencap -p > out/notready.png")
    raise SystemExit(1)
# the Kaaba button sits at the end of the location bar, right side, under the status bar
btn = None
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if m.group(1) in ("القبلة", "Qibla"):
        a, b, c, d = map(int, m.groups()[1:]); btn = ((a + c) // 2, (b + d) // 2); break
if btn is None: btn = (975, 244)
print("tapping the Kaaba button at", btn, flush=True)
sh("adb shell input tap %d %d" % btn)
time.sleep(12)
sh("adb exec-out screencap -p > out/qibla_open.png")
x = dump("final"); t = texts(x)
print("PANEL OPEN:", any("بوصلة القبلة" in s for s in t), flush=True)
print("texts seen:", t[:8], flush=True)
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
sh("adb logcat -d -t 400 > out/log.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("focus after tap:", focus(), flush=True)
print("DONE", flush=True)
