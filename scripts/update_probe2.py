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
sh("adb logcat -c")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity >/dev/null 2>&1"); time.sleep(10)
x=dump("open"); shot("p_open"); open("out/p_open.txt","w").write("\n".join(texts(x)))
print("OPEN:", texts(x), flush=True)
print("tap check:", tap_exact(x,"التحقق من وجود تحديث"), flush=True)
for i in range(6):
    time.sleep(5); y=dump(f"chk{i}"); t=texts(y)
    open(f"out/p_chk{i}.txt","w").write("\n".join(t))
    print(f"CHK{i}:", t, flush=True)
    if any("تحديث متاح" in s for s in t): shot("p_available"); break
z=dump("avail"); shot("p_avail2")
print("tap install:", tap_exact(z,"تحديث الآن"), flush=True)
for i in range(12):
    time.sleep(5); w=dump(f"dl{i}"); t=texts(w)
    open(f"out/p_dl{i}.txt","w").write("\n".join(t))
    shot(f"p_dl{i}")
    print(f"DL{i}:", t[:8], flush=True)
sh("adb logcat -d > out/logcat.txt")
sh("adb shell 'ls -l /data/user/0/com.kami.prayers/cache/update 2>/dev/null' > out/cache.txt")
