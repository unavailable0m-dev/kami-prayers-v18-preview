# RTL check: force the emulator to Arabic (his phone's layout direction), install the build,
# then screenshot the Qibla panel and the month calendar panel so both close controls and the
# card gaps can be measured on the same screen.
import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh("adb pull /sdcard/ui.xml %s/ui_%s.xml >/dev/null 2>&1" % (OUT, tag))
    p="%s/ui_%s.xml" % (OUT, tag)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups())
        t=re.search(r'\btext="([^"]*)"', s); d=re.search(r'content-desc="([^"]*)"', s)
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else ""),desc=(d.group(1) if d else "")))
def find(xml,*c):
    ns=nodes(xml)
    for t in c:
        for n in ns:
            if t.lower() in (n['text']+" "+n['desc']).lower(): return n
    return None
sh("adb install -r -g test/app3.apk 2>&1 | tail -1", flush=True)
print("cmd list:", [l for l in sh("adb shell cmd -l 2>/dev/null").splitlines() if "widget" in l.lower()], flush=True)
print("appwidget help:", sh("adb shell cmd appwidget 2>&1 | head -6"), flush=True)
print("pick activity:", sh("adb shell am start -a android.appwidget.action.APPWIDGET_PICK 2>&1 | head -3"), flush=True)
time.sleep(5); shot("a1_pick")
x=dump("pick"); print("pick texts:", [q['text'] for q in nodes(x) if q['text']][:14], flush=True)
sh("adb shell am force-stop com.kami.prayers")
print("DONE", flush=True)
