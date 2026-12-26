import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml >/dev/null 2>&1")
    p=f"{OUT}/ui_{tag}.xml"
    return open(p,encoding="utf-8",errors="replace").read() if os.path.exists(p) else ""
def texts(x): return [t for t in re.findall(r'text="([^"]*)"',x) if t.strip()]
def tap_text(x, needle):
    for m in re.finditer(r'<node [^>]*text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x):
        if needle in m.group(1):
            a,b,c,d=map(int,m.groups()[1:]); sh(f"adb shell input tap {(a+c)//2} {(b+d)//2}"); return True
    return False
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(12)
sh("adb logcat -c")
print("== start UpdateActivity", flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity >/dev/null 2>&1")
time.sleep(12)
x=dump("check"); shot("u_check")
open("out/check_texts.txt","w").write("\n".join(texts(x)))
print("CHECK TEXTS:", texts(x)[:12], flush=True)
# tap the update/install button
tapped=False
for needle in ("تحديث","تنزيل","تحميل","تثبيت"):
    if tap_text(x, needle): tapped=True; print("tapped",needle,flush=True); break
open("out/tapped.txt","w").write(str(tapped))
for i in range(10):
    time.sleep(5)
    y=dump(f"dl{i}")
    t=texts(y)
    open(f"out/dl_{i}_texts.txt","w").write("\n".join(t))
    shot(f"u_dl{i}")
    if any(("التغييرات فقط" in s) or ("جارٍ" in s) or ("٪" in s) or ("%" in s) for s in t):
        print(f"DL{i}:", t[:10], flush=True)
    if any(("تم" in s and "تنزيل" in s) or ("تثبيت" in s) for s in t): pass
sh("adb logcat -d | grep -iE 'KAMI_UPD|kami.prayers.*(patch|delta)|base mismatch|sha256' > out/upd_log.txt")
print("done", flush=True)
