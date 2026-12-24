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
    sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def citykey():
    x=sh("adb shell grep -h key_city_name /data/data/com.kami.prayers/shared_prefs/*.xml 2>/dev/null")
    m=re.search(r'key_city_name">([^<]*)<',x)
    return m.group(1) if m else None
def geofix(n=3):
    for _ in range(n):
        sh("adb emu geo fix 31.0019 30.7885"); time.sleep(2)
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
sh("adb root"); time.sleep(5)
sh("adb shell svc wifi enable"); sh("adb shell svc data enable")
sh("adb shell settings put global airplane_mode_on 0")
sh("adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state false >/dev/null 2>&1")
sh("adb logcat -c"); time.sleep(2)

# ---------- phase A: online setup with location ----------
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(12)
ns=dismiss(nodes(dump("A1_launch")),"A1")
print("A screen:",labels(ns)[:10],flush=True); shot("A1_launch")
geofix(3)
loc=find(ns,r"^استخدم موقعي$")
if loc:
    sh(f"adb shell input tap {loc['x']} {loc['y']}"); time.sleep(6); geofix(3); time.sleep(6)
ns=nodes(dump("A2_located")); print("A after locate:",labels(ns)[:12],flush=True); shot("A2_located")
print("A stored city:", citykey(),flush=True)
conf=find(ns,r"تأكيد وفتح التطبيق")
if conf:
    tap(conf,"confirm"); time.sleep(10)
ns=nodes(dump("A3_card")); print("A card:",labels(ns)[:14],flush=True); shot("A3_card")
print("A stored city after confirm:", citykey(),flush=True)
print("A KAMI_CITY:", sh("adb logcat -d -s KAMI_CITY:* | tail -8").strip(),flush=True)

# ---------- phase B: offline re-locate ----------
sh("adb shell svc wifi disable"); sh("adb shell svc data disable")
sh("adb shell settings put global airplane_mode_on 1")
sh("adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true >/dev/null 2>&1")
time.sleep(3)
print("B airplane:", sh("adb shell settings get global airplane_mode_on").strip(),flush=True)
sh("adb logcat -c")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(10)
ns=dismiss(nodes(dump("B1_launch")),"B1")
print("B screen:",labels(ns)[:12],flush=True); shot("B1_launch")
target=find(ns,r"(تحديد الموقع والمدينة|تحديث المواقيت والموقع)")
if target:
    tap(target,"locate-row"); time.sleep(4)
    ns=nodes(dump("B2_dialog")); print("B dialog:",labels(ns)[:14],flush=True); shot("B2_dialog")
    loc2=find(ns,r"^استخدم موقعي$")
    if loc2:
        sh(f"adb shell input tap {loc2['x']} {loc2['y']}"); time.sleep(6); geofix(3); time.sleep(8)
    ns=nodes(dump("B3_after")); print("B after locate:",labels(ns)[:14],flush=True); shot("B3_after")
    for t in ("موافق","تم","حفظ","تأكيد"):
        b=find(ns, "^"+t+"$")
        if b: tap(b,"confirm-"+t); break
    ns=nodes(dump("B4_final")); print("B final:",labels(ns)[:14],flush=True); shot("B4_final")
print("B stored city:", citykey(),flush=True)
print("B KAMI_CITY:", sh("adb logcat -d -s KAMI_CITY:* | tail -10").strip(),flush=True)
c=citykey()
print("RESULT:", "PASS" if c and not re.search(r"[0-9]+\.[0-9]+°", c) and c.strip() else "FAIL",flush=True)
