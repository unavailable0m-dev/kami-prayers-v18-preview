# Minimal Qibla panel check (v4).
# The app's own PrayerLiveUpdateService can ANR on a starved emulator, so the ANR dialog is
# kept visible and answered with "Wait" (hiding it makes the system drop the app instead).
# Then: wait for the app's own prayer rows, tap the Kaaba button, screenshot, crash buffer.
import re, subprocess, time, os
OUT = "out"; os.makedirs(OUT, exist_ok=True)
DIR = "/data/user/0/com.kami.prayers/shared_prefs"; PP = DIR + "/prayer_times_prefs.xml"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def prefs():
    open('/tmp/pw.xml', 'w', encoding='utf-8').write(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
        "    <int name=\"key_calc_method\" value=\"1\" />\n"
        "    <string name=\"key_city_name\">Cairo, Egypt</string>\n</map>\n")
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
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_%s.xml >/dev/null 2>&1" % tag)
    p = 'out/ui_%s.xml' % tag
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
def texts(x): return re.findall(r'text="([^"]+)"', x)
def focus(): return sh("adb shell dumpsys window 2>/dev/null | grep -m1 mCurrentFocus").strip()
def tap_wait(x):
    for m in re.finditer(r'<node [^>]*text="(?:Wait|انتظار)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        a, b, c, d = map(int, m.groups()); sh("adb shell input tap %d %d" % ((a + c) // 2, (b + d) // 2)); return True
    return False

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip() == "1": break
    time.sleep(3)
print("boot completed", flush=True)
sh("adb shell settings put global hide_error_dialogs 0")
sh("adb shell input keyevent 224"); sh("adb shell wm dismiss-keyguard")
time.sleep(25)
prefs()
# the app's own PrayerLiveUpdateService misses Android 15's 10s foreground deadline on this
# starved emulator and kills the process before the UI can be driven. Disable just that
# component for the test run; the Qibla panel does not use it.
for cmd in ("pm disable-user --user 0", "pm disable --user 0"):
    out = sh("adb shell %s com.kami.prayers/com.example.notification.PrayerLiveUpdateService 2>&1" % cmd).strip()
    print("disable service (%s): %s" % (cmd, out), flush=True)
    if "disabled" in out: break
print("launcher stop:", sh("adb shell am force-stop com.android.launcher3 2>&1").strip()[:120], flush=True)
act = sh("adb shell cmd package resolve-activity --brief com.kami.prayers 2>/dev/null | tail -1").strip()
print("activity:", act, flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
print(sh("adb shell am start -W -n " + act).replace(chr(10), " | ")[:260], flush=True)

ready = False; x = ""
for i in range(18):
    time.sleep(4); x = dump("n%d" % i); t = texts(x)
    if any(("الفجر" in s) or ("الظهر" in s) or ("المغرب" in s) for s in t):
        ready = True; break
    if any("responding" in s for s in t):
        print("  dialog up, answering Wait then bringing the app forward:", t[:2], flush=True)
        tap_wait(x); time.sleep(3)
        sh("adb shell am start -n " + act)
        time.sleep(4); continue
    print("  focus:", focus(), "texts:", t[:3], flush=True)
print("APP READY:", ready, flush=True)
sh("adb exec-out screencap -p > out/header.png")
if not ready:
    sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
    sh("adb logcat -d -t 500 > out/log.txt 2>/dev/null")
    sh("adb exec-out screencap -p > out/notready.png")
    raise SystemExit(1)

btn = None
for m in re.finditer(r'<node [^>]*content-desc="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
    if m.group(1) in ("القبلة", "Qibla"):
        a, b, c, d = map(int, m.groups()[1:]); btn = ((a + c) // 2, (b + d) // 2); break
if btn is None: btn = (975, 244)
print("kaaba button at", btn, flush=True)
opened = False
for attempt in range(3):
    sh("adb shell input tap %d %d" % btn)
    time.sleep(10)
    x2 = dump("o%d" % attempt); t2 = texts(x2)
    if any("بوصلة القبلة" in s for s in t2):
        opened = True; break
    if any("responding" in s for s in t2):
        print("  ANR dialog after tap, answering Wait", flush=True)
        tap_wait(x2); time.sleep(6)
    print("  attempt", attempt, "focus:", focus(), "texts:", t2[:4], flush=True)
print("PANEL OPEN:", opened, flush=True)
sh("adb exec-out screencap -p > out/qibla_open.png")
time.sleep(1)
sh("adb exec-out screencap -p > out/qibla_open2.png")
sh("adb logcat -d -b crash > out/crash.txt 2>/dev/null")
sh("adb logcat -d -t 500 > out/log.txt 2>/dev/null")
print("crash bytes:", os.path.getsize("out/crash.txt"), flush=True)
print("DONE", flush=True)
