import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml >/dev/null 2>&1")
    p=f"{OUT}/ui_{tag}.xml"
    return open(p,encoding="utf-8",errors="replace").read() if os.path.exists(p) else ""
def texts(x): return [t for t in re.findall(r'text="([^"]*)"',x) if t.strip()]
def tap_exact(x, needle):
    for m in re.finditer(r'<node [^>]*text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        if m.group(1).strip()==needle:
            a,b,c,d=map(int,m.groups()[1:]); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); return True
    return False
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(12)
sh("adb shell appops set com.kami.prayers REQUEST_INSTALL_PACKAGES allow")
uid=sh("adb shell stat -c '%u' /data/user/0/com.kami.prayers").strip()
open("out/uid.txt","w").write(uid)
sh("adb logcat -c")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity >/dev/null 2>&1"); time.sleep(10)
x=dump("open")
tap_exact(x,"التحقق من وجود تحديث"); time.sleep(6)
y=dump("offer"); open("out/offer.txt","w").write("\n".join(texts(y)))
before=sh(f"adb shell dumpsys netstats detail | grep -A2 'uid={uid}' | head -40")
open("out/net_before.txt","w").write(before)
t0=time.time()
tap_exact(y,"تحديث الآن")
log=open("out/status.txt","w")
first=None
for i in range(60):
    time.sleep(0.4)
    t=texts(dump(f"s{i}"))
    if first is None and any(("Do you want to update" in s) or ("تثبيت" in s) or ("جارٍ" in s) for s in t):
        first=time.time()-t0; log.write(f"first-change {first:.2f}s: {' | '.join(t[:5])}\n"); log.flush()
    if any(("التغييرات فقط" in s) or ("النسخة الكاملة" in s) for s in t):
        log.write(f"PATH-TEXT {i}: {' | '.join(t[:5])}\n"); log.flush()
log.write(f"elapsed {time.time()-t0:.2f}s first_change {first}\n"); log.close()
after=sh(f"adb shell dumpsys netstats detail | grep -A2 'uid={uid}' | head -40")
open("out/net_after.txt","w").write(after)
sh("adb shell 'ls -l /data/user/0/com.kami.prayers/cache/update' > out/cache4.txt 2>&1")
sh("adb logcat -d > out/logcat4.txt")
