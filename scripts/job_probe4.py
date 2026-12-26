# Notification proof, chained: app closed, job forced to run, notification appears.
# Differences from probe 3: the job id is read from dumpsys instead of assumed, and the
# process is really killed (am kill, then kill -9 as root) before the job is forced.
import subprocess, time, os, re
OUT = "out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def save(n, t): open(f"{OUT}/{n}", "w").write(t or "")
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(15)
sh("adb install -r -g test/app4.apk")
save("install.txt", sh("adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName'"))
sh("adb shell pm clear com.kami.prayers")
sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(45)
save("logcat_launch.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateScheduler|UpdateBootstrap' | tail -30"))
jobs = sh("adb shell dumpsys jobscheduler | grep -A14 'JOB #.*kami'")
save("jobs_after_launch.txt", jobs)
m = re.search(r'JOB #u0a(\d+)/(\d+)', jobs)
job_id = m.group(2) if m else None
print("job id:", job_id, flush=True)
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
sh("adb logcat -c")
if job_id:
    save("job_run_cmd.txt", sh(f"adb shell cmd jobscheduler run -f com.kami.prayers {job_id} 2>&1"))
else:
    save("job_run_cmd.txt", "no job id found\n")
hit = None
for i in range(10):
    time.sleep(6)
    n = sh("adb shell dumpsys notification --noredact | grep -i -A12 'pkg=com.kami.prayers' | head -50")
    if "تحديث" in n or "kami_updates" in n:
        hit = i; save(f"notif_hit_{i}.txt", n); break
save("notif_after_run.txt", sh("adb shell dumpsys notification --noredact | grep -i -B2 -A16 'com.kami.prayers' | head -90"))
save("sched_history.txt", sh("adb shell dumpsys jobscheduler | grep -E 'u0a[0-9]+/%s' | tail -12" % (job_id or '0')))
save("logcat_run.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateJob|UpdateChecker|Notification' | tail -40"))
sh("adb shell cmd statusbar expand-notifications"); time.sleep(4)
sh("adb exec-out screencap -p > out/shade.png")
print("notification found at poll:", hit, flush=True)
print("DONE", flush=True)
