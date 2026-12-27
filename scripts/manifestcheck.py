import subprocess, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True)
sh("adb root"); sh("adb wait-for-device")
import time
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed").stdout.strip()=="1": break
    time.sleep(3)
for name in ("test/a68.apk","test/a68b.apk"):
    r=sh("adb install -r -g %s" % name)
    print(name, "rc=%d" % r.returncode, (r.stdout+r.stderr).strip()[:400], flush=True)
