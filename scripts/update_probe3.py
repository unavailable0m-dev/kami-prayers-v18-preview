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
sh("adb logcat -c")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity >/dev/null 2>&1"); time.sleep(10)
x=dump("open")
print("tap check:", tap_exact(x,"التحقق من وجود تحديث"), flush=True)
time.sleep(6)
y=dump("offer"); open("out/offer.txt","w").write("\n".join(texts(y))); shot("offer")
print("OFFER:", texts(y), flush=True)
print("tap install:", tap_exact(y,"تحديث الآن"), flush=True)
log=open("out/status.txt","w")
for i in range(30):
    time.sleep(1)
    t=texts(dump(f"s{i}"))
    line=f"{i}s: " + " | ".join(t[:6])
    log.write(line+"\n"); log.flush()
    if any(("التغييرات فقط" in s) or ("النسخة الكاملة" in s) or ("تم التنزيل" in s) or ("تثبيت" in s) for s in t):
        print("HIT", line, flush=True); shot(f"hit{i}")
log.close()
sh("adb shell 'ls -l /data/user/0/com.kami.prayers/cache/update' > out/cache2.txt 2>&1")
sh("adb logcat -d > out/logcat3.txt")
