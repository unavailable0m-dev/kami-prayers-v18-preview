import re, subprocess, time, os, sys
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml >/dev/null 2>&1")
    p=f"{OUT}/ui_{tag}.xml"
    return open(p,encoding="utf-8",errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups()); t=re.search(r'\btext="([^"]*)"',s); d=re.search(r'content-desc="([^"]*)"',s)
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else ""),desc=(d.group(1) if d else "")))
    return out
def find(ns,pat):
    for n in ns:
        lab=(n["text"] or n["desc"]).strip()
        if lab and re.search(pat,lab): return n
def labels(ns): return [(n["text"] or n["desc"])[:44] for n in ns if (n["text"] or n["desc"])]
def tap(n,why):
    print(f"-- tap [{why}] '{(n['text'] or n['desc'])[:40]}'",flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(4)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def prefs():
    return sh("adb shell cat /data/data/com.kami.prayers/shared_prefs/prayer_times_prefs.xml 2>/dev/null")
def citykey():
    x=prefs(); m=re.search(r'name="key_city_name">([^<]*)<',x)
    return m.group(1) if m else None

def dismiss(ns,tag):
    for k in range(6):
        b=None
        for t in ("المتابعة بدون الصلاحية","تخطي","ليس الآن","التالي","تم","Wait","انتظار"):
            for n in ns:
                if (n["text"] or "").strip()==t: b=n; break
            if b: break
        if not b: break
        print("dismiss:",(b["text"] or b["desc"])[:30],flush=True)
        sh(f"adb shell input tap {b['x']} {b['y']}"); time.sleep(3)
        ns=nodes(dump(tag+f"_d{k}"))
    return ns

print("version:", sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionName").strip(),flush=True)
sh("adb root"); time.sleep(4)
sh("adb logcat -c")
# offline so the system geocoder cannot answer
sh("adb shell svc wifi disable"); sh("adb shell svc data disable")
sh("adb shell settings put global airplane_mode_on 1")
sh("adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true >/dev/null 2>&1")
time.sleep(3)
print("airplane:", sh("adb shell settings get global airplane_mode_on").strip(),flush=True)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(12)
ns=dismiss(nodes(dump("1_launch")),"1")
print("screen:",labels(ns)[:10],flush=True); shot("1_launch")
# set a location and use it
sh("adb emu geo fix 31.0019 30.7885"); time.sleep(2)
ns=nodes(dump("2_setup"))
loc=find(ns,r"^استخدم موقعي$")
if loc:
    tap(loc,"use-my-location"); time.sleep(10)
    ns=nodes(dump("3_after_locate")); print("after locate:",labels(ns)[:14],flush=True); shot("3_after_locate")
city=None
conf=find(ns,r"تأكيد وفتح التطبيق")
if conf:
    tap(conf,"confirm-setup"); time.sleep(10)
    ns=nodes(dump("4_after_confirm")); print("after confirm:",labels(ns)[:16],flush=True); shot("4_after_confirm")
print("stored city (prefs):", citykey(),flush=True)
print("KAMI_CITY log:", sh("adb logcat -d -s KAMI_CITY:* | tail -12").strip(),flush=True)
shot("5_card")
card=labels(ns)
print("card labels:",card[:12],flush=True)
print("RESULT:", "PASS" if (citykey() and not re.search(r"[-0-9]+\.[0-9]+°", citykey() or "")) else "FAIL",flush=True)
