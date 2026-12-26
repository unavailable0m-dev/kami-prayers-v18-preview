# Notification proof, chained and timestamped.
# 1. install his 1.0.14 (no pm clear: the setup sheet is skipped with prefs instead)
# 2. launch so the provider schedules the job; read the real job id from dumpsys
# 3. HOME, kill the process for real, confirm it is gone
# 4. force the job; a notification whose `when` is after the forced run proves the chain
import subprocess, time, os, re, sys
OUT = "out"; os.makedirs(OUT, exist_ok=True)
DIR = "/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def save(n, t): open(f"{OUT}/{n}", "w").write(t or "")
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
def notif_block():
    return sh("adb shell dumpsys notification --noredact | grep -i -A16 'pkg=com.kami.prayers' | head -60")
def notif_when():
    b = notif_block()
    m = re.search(r'when=(\d+)/', b)
    return int(m.group(1)) if m else None

sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(15)
APK = sys.argv[1] if len(sys.argv) > 1 else "test/app4.apk"
print("installing", APK, flush=True)
sh("adb install -r -g " + APK)
save("install.txt", sh("adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName'"))
prefs()
sh("adb logcat -c")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
job_id = None
for i in range(15):
    time.sleep(4)
    jobs = sh("adb shell dumpsys jobscheduler | grep -A14 'JOB #.*kami'")
    if jobs.strip():
        save("jobs_after_launch.txt", jobs)
        m = re.search(r'JOB #u0a(\d+)/(\d+)', jobs)
        if m: job_id = m.group(2); break
print("job id:", job_id, flush=True)
save("logcat_launch.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateScheduler|UpdateBootstrap' | tail -30"))
before = notif_when()
print("notification before the forced run:", before, flush=True)
sh("adb shell input keyevent KEYCODE_HOME"); time.sleep(3)
sh("adb shell am kill com.kami.prayers"); time.sleep(3)
alive = sh("adb shell ps -A | grep kami").strip()
if alive:
    pid = alive.split()[1]
    print("still alive after am kill, kill -9", pid, flush=True)
    sh("adb shell kill -9 " + pid); time.sleep(3)
alive2 = sh("adb shell ps -A | grep kami").strip()
save("proc_after_kill.txt", alive2 or "process gone\n")
print("process gone:", not alive2, flush=True)
save("jobs_before_run.txt", sh("adb shell dumpsys jobscheduler | grep -A14 'JOB #.*kami'"))
t0 = int(sh("adb shell date +%s%3N").strip() or "0")
print("forced run at", t0, flush=True)
sh("adb logcat -c")
if job_id:
    save("job_run_cmd.txt", sh(f"adb shell cmd jobscheduler run -f com.kami.prayers {job_id} 2>&1"))
else:
    save("job_run_cmd.txt", "no job id found\n")
hit = None; when = None
for i in range(12):
    time.sleep(5)
    when = notif_when()
    if when and when >= t0:
        hit = i; save(f"notif_hit_{i}.txt", notif_block()); break
print("notification after the forced run:", when, "hit at poll:", hit, flush=True)
save("notif_after_run.txt", notif_block())
save("sched_history.txt", sh("adb shell dumpsys jobscheduler | grep -E 'u0a[0-9]+/%s' | tail -14" % (job_id or '0')))
save("logcat_run.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateJob|UpdateChecker' | tail -40"))
sh("adb shell cmd statusbar expand-notifications"); time.sleep(4)
sh("adb exec-out screencap -p > out/shade.png")
print("DONE", flush=True)
