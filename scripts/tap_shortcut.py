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
def labels(ns): return [(n["text"] or n["desc"])[:40] for n in ns if (n["text"] or n["desc"])]
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")

print(sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionName"),flush=True)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
time.sleep(10)
print("shortcuts registered:", sh("adb shell cmd shortcut get-shortcuts --user 0 com.kami.prayers 2>&1").strip()[:800],flush=True)
shot("1_after_launch")
sh("adb shell input keyevent KEYCODE_HOME"); time.sleep(4)
ns=nodes(dump("2_home")); print("home:",labels(ns)[:12],flush=True); shot("2_home")
icon=find(ns,r"Kami")
if not icon:
    sh("adb shell input keyevent 284"); time.sleep(4)
    ns=nodes(dump("3_apps")); print("all-apps:",labels(ns)[:16],flush=True); shot("3_apps")
    icon=find(ns,r"Kami")
if not icon:
    sh("adb shell input swipe 540 2200 540 700 250"); time.sleep(3)
    ns=nodes(dump("3_drawer")); print("drawer:",labels(ns)[:16],flush=True); shot("3_drawer")
    icon=find(ns,r"Kami")
ok=False
if icon:
    print("icon at",icon["x"],icon["y"],flush=True)
    sh(f"adb shell input swipe {icon['x']} {icon['y']} {icon['x']} {icon['y']} 2000"); time.sleep(4)
    ns=nodes(dump("4a_lp"))
    if not find(ns,r"(التحقق من وجود تحديث|تحديث)"):
        sh(f"adb shell input swipe {icon['x']} {icon['y']-45} {icon['x']} {icon['y']-45} 2500"); time.sleep(4)
        ns=nodes(dump("4b_lp"))
    ns=nodes(dump("4_longpress")); print("long-press menu:",labels(ns)[:16],flush=True); shot("4_longpress")
    sc=find(ns,r"(التحقق من وجود تحديث|تحديث)")
    if sc:
        print("tap shortcut:",(sc["text"] or sc["desc"])[:40],flush=True)
        sh(f"adb shell input tap {sc['x']} {sc['y']}"); time.sleep(8)
        shot("5_after_shortcut")
        r=sh("adb shell dumpsys activity activities | grep -m3 -E 'mResumedActivity|topResumedActivity'").strip()
        print("resumed:",r,flush=True)
        log=sh("adb logcat -d -s KAMI_UPD:* | tail -10"); print(log,flush=True)
        ok = "UpdateActivity" in r
    else:
        print("shortcut entry not found in long-press menu",flush=True)
print("RESULT:", "PASS shortcut opened UpdateActivity" if ok else "FAIL",flush=True)
sys.exit(0 if ok else 1)
