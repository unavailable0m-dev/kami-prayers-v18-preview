import re, subprocess, time, os, sys
OUT="out"; os.makedirs(OUT, exist_ok=True)
PP="/data/user/0/com.kami.prayers/shared_prefs/prayer_times_prefs.xml"
BAD="31.03\u00b0, 31.18\u00b0"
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
def labels(ns): return [(n["text"] or n["desc"])[:40] for n in ns if (n["text"] or n["desc"])]
def find(ns,pat):
    for n in ns:
        lab=(n["text"] or n["desc"]).strip()
        if lab and re.search(pat,lab): return n
def tap(n,why):
    print(f"-- tap [{why}] '{(n['text'] or n['desc'])[:36]}'",flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(3)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1"))
    return m.group(1) if m else None
def dismiss(ns,tag):
    for k in range(8):
        b=None
        for t in ("المتابعة بدون الصلاحية","تخطي","ليس الآن","التالي","تم","Wait","انتظار"):
            for n in ns:
                if (n["text"] or "").strip()==t: b=n; break
            if b: break
        if not b: break
        sh(f"adb shell input tap {b['x']} {b['y']}"); time.sleep(3)
        ns=nodes(dump(tag+f"_d{k}"))
    return ns

print("version:", sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionName").strip(),flush=True)
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb logcat -c")
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(12)
ns=dismiss(nodes(dump("1")),"1"); print("screen:",labels(ns)[:8],flush=True); shot("1_screen")
# complete setup: city -> Cairo, method -> Egyptian, confirm
c=find(ns,r"اختيار المدينة")
if c:
    tap(c,"city"); ns=nodes(dump("2")); print("picker:",labels(ns)[:10],flush=True)
    p=find(ns,r"(Cairo|القاهرة)")
    if p: tap(p,"cairo")
ns=dismiss(nodes(dump("3")),"3"); print("after city:",labels(ns)[:10],flush=True)
m=find(ns,r"اختيار طريقة الحساب")
if m:
    tap(m,"method"); ns=nodes(dump("4"))
    o=find(ns,r"(Egyptian|أم القرى)")
    if o: tap(o,"egyptian")
ns=dismiss(nodes(dump("5")),"5")
conf=find(ns,r"تأكيد وفتح التطبيق")
if conf: tap(conf,"confirm"); time.sleep(8)
ns=dismiss(nodes(dump("6")),"6"); print("after confirm:",labels(ns)[:10],flush=True); shot("6_after_confirm")
print("prefs exists:", sh(f"adb shell ls -l {PP} 2>&1").strip()[:120],flush=True)
print("prefs city:", city(),flush=True)
print("prefs keys:", sh(f"adb shell grep -o 'name=\"[a-z_0-9]*\"' {PP} 2>/dev/null | sort -u | head -8").strip()[:300],flush=True)
