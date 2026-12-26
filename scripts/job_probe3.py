import subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def save(n,t): open(f"{OUT}/{n}","w").write(t or "")
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(15)
sh("adb install -r -g test/app4.apk")
save("install.txt", sh("adb shell dumpsys package com.kami.prayers | grep -E 'versionCode|versionName'"))
sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(45)
save("logcat_launch.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateScheduler|UpdateBootstrap' | tail -30"))
save("jobs_after_launch.txt", sh("adb shell dumpsys jobscheduler | grep -A12 'JOB #.*kami'"))
sh("adb shell input keyevent KEYCODE_HOME"); time.sleep(3)
sh("adb shell am kill com.kami.prayers"); time.sleep(3)
save("proc_after_kill.txt", sh("adb shell ps -A | grep kami"))
save("jobs_before_run.txt", sh("adb shell dumpsys jobscheduler | grep -A12 'JOB #.*kami'"))
sh("adb logcat -c")
save("job_run_cmd.txt", sh("adb shell cmd jobscheduler run -f com.kami.prayers 7301 2>&1"))
for i in range(6):
    time.sleep(6)
    n = sh("adb shell dumpsys notification --noredact | grep -i -A10 'pkg=com.kami.prayers' | head -40")
    if "1.0.18" in n or "تحديث" in n:
        save(f"notif_hit_{i}.txt", n); break
save("notif_after_run.txt", sh("adb shell dumpsys notification --noredact | grep -i -B2 -A14 'com.kami.prayers' | head -80"))
save("sched_history.txt", sh("adb shell dumpsys jobscheduler | grep -E 'u0a209/7301' | tail -10"))
save("logcat_run.txt", sh("adb logcat -d | grep -iE 'KAMI_UPD|UpdateJob|UpdateChecker|notification' | tail -40"))
sh("adb shell cmd statusbar expand-notifications"); time.sleep(4)
sh("adb exec-out screencap -p > out/shade.png")
