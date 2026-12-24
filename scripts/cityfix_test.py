import re, subprocess, time, os, sys
OUT="out"; os.makedirs(OUT, exist_ok=True)
PREFS="/data/user/0/com.kami.prayers/shared_prefs/prayer_times_prefs.xml"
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
def labels(ns): return [(n["text"] or n["desc"])[:44] for n in ns if (n["text"] or n["desc"])]
def find(ns,pat):
    for n in ns:
        lab=(n["text"] or n["desc"]).strip()
        if lab and re.search(pat,lab): return n
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def dismiss(ns,tag):
    for k in range(6):
        b=None
        for t in ("المتابعة بدون الصلاحية","تخطي","ليس الآن","التالي","تم","Wait","انتظار"):
            for n in ns:
                if (n["text"] or "").strip()==t: b=n; break
            if b: break
        if not b: break
        sh(f"adb shell input tap {b['x']} {b['y']}"); time.sleep(3)
        ns=nodes(dump(tag+f"_d{k}"))
    return ns
def all_prefs_paths():
    out=sh("adb shell ls -1 /data/user/0/com.kami.prayers/shared_prefs/ 2>/dev/null").strip()
    return [ '/data/user/0/com.kami.prayers/shared_prefs/'+x for x in out.splitlines() if x.strip().endswith('.xml') ]
def read_prefs():
    return sh(f"adb shell cat {PREFS} 2>&1")
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', read_prefs())
    return m.group(1) if m else None
def set_bad_city():
    """write the app's own coordinate fallback string into the prefs file, preserving owner/selinux"""
    uid=sh("adb shell dumpsys package com.kami.prayers | grep -m1 userId= | sed 's/.*userId=\\([0-9]*\\).*/\\1/'").strip()
    sh("adb shell \"mkdir -p /data/user/0/com.kami.prayers/shared_prefs\"")
    cur=read_prefs()
    if '</map>' not in cur:
        cur="<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n"
    if 'key_city_name' in cur:
        new=re.sub(r'name="key_city_name">[^<]*<', 'name="key_city_name">'+BAD+'<', cur)
    else:
        new=cur.replace('</map>','    <string name="key_city_name">'+BAD+'</string>\n</map>') if '</map>' in cur else cur
    open('/tmp/prefs_bad.xml','w',encoding='utf-8').write(new)
    sh("adb push /tmp/prefs_bad.xml /sdcard/prefs_bad.xml")
    sh(f"adb shell \"cp /sdcard/prefs_bad.xml {PREFS}\"")
    sh(f"adb shell \"chown {uid}:{uid} {PREFS}; chmod 660 {PREFS}; restorecon {PREFS}\"")
    print("wrote bad city; now:", city(),flush=True)
def launch():
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    time.sleep(11)
    return dismiss(nodes(dump("launch")),"l")

print("version:", sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionName").strip(),flush=True)
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(5)
print("shell id:", sh("adb shell id").strip(),flush=True)
print("prefs dir:", sh("adb shell ls -l /data/user/0/com.kami.prayers/shared_prefs/ 2>&1").strip()[:300],flush=True)
print("providers:", sh("adb shell dumpsys package com.kami.prayers | grep -iE 'Provider|cityfix' | head -12").strip()[:600],flush=True)
paths=all_prefs_paths()
print("prefs files:", paths,flush=True)
for pp in paths: print("  ", pp, "->", sh(f"adb shell grep -h key_city_name {pp} 2>/dev/null").strip()[:120],flush=True)
print("prefs readable:", 'map' in read_prefs(),flush=True)
sh("adb logcat -c")

# ---------- phase A: online, startup repair ----------
sh("adb shell svc wifi enable"); sh("adb shell svc data enable")
sh("adb shell settings put global airplane_mode_on 0")
sh("adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state false >/dev/null 2>&1")
ns=launch(); print("A screen:",labels(ns)[:8],flush=True)
print("A boot log:", sh("adb logcat -d | grep -iE 'kami|cityfix' | tail -25").strip(),flush=True)
# write a complete, valid prefs file the app will load (setup confirmed, city Cairo)
pp='/data/user/0/com.kami.prayers/shared_prefs/prayer_times_prefs.xml'
GOOD="Cairo, Egypt"
uid=sh("adb shell dumpsys package com.kami.prayers | grep -m1 userId= | sed 's/.*userId=\\([0-9]*\\).*/\\1/'").strip()
def write_prefs(city_label):
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
         "    <string name=\"key_city_name\">"+city_label+"</string>\n"
         "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
    open('/tmp/prefs_w.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/prefs_w.xml /sdcard/prefs_w.xml >/dev/null 2>&1")
    sh("adb shell \"mkdir -p /data/user/0/com.kami.prayers/shared_prefs\"")
    sh(f"adb shell \"cp /sdcard/prefs_w.xml {pp}\"")
    sh(f"adb shell \"chown {uid}:{uid} {pp}; chmod 660 {pp}\"")
    # copy the SELinux label of a file the app itself created in the same dir
    ref="/data/user/0/com.kami.prayers/shared_prefs/kami_widget_glass.xml"
    ctx=sh(f"adb shell ls -Z {ref} 2>/dev/null").split()
    if ctx:
        sh(f"adb shell chcon {ctx[0]} {pp} 2>/dev/null || true")
    print("   selinux now:", sh(f"adb shell ls -Z {pp} 2>&1").strip()[:120],flush=True)
    de=pp.replace('/data/user/0/','/data/user_de/0/')
    sh(f"adb shell \"cp {pp} {de}\"")
    sh(f"adb shell \"chown {uid}:{uid} {de}; chmod 660 {de}\"")
    if ctx: sh(f"adb shell chcon {ctx[0]} {de} 2>/dev/null || true")
    print("   de file:", sh(f"adb shell ls -l {de} 2>&1").strip()[:120],flush=True)
write_prefs(GOOD)
print("A dirs:", sh("adb shell ls -l /data/user/0/com.kami.prayers/shared_prefs/ /data/user_de/0/com.kami.prayers/shared_prefs/ 2>&1").strip()[:500],flush=True)
print("A wrote good city:", city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3)
ns=launch(); time.sleep(4)
print("A app city with good prefs:", city(),flush=True)
print("A labels:",labels(ns)[:10],flush=True); shot("A0_good")
write_prefs(BAD); print("A wrote bad:", city(),flush=True); shot("A1_bad_written")
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3)
sh("adb logcat -c")
ns=launch(); time.sleep(4)
a_city=city(); time.sleep(3); a_city2=city(); time.sleep(8); a_city3=city()
print("A city after restart (t+0,t+3,t+11):", a_city, "|", a_city2, "|", a_city3,flush=True)
print("A log:", sh("adb logcat -d | grep -iE 'kami_city|cityfix|CityFix' | tail -25").strip(),flush=True)
shot("A2_after_repair")

# ---------- phase B: offline, startup repair ----------
sh("adb shell svc wifi disable"); sh("adb shell svc data disable")
sh("adb shell settings put global airplane_mode_on 1")
sh("adb shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true >/dev/null 2>&1")
time.sleep(3)
print("B airplane:", sh("adb shell settings get global airplane_mode_on").strip(),flush=True)
write_prefs(BAD); print("B wrote bad:", city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(3)
sh("adb logcat -c")
ns=launch(); time.sleep(4)
b_city=city(); time.sleep(4); b_city2=city()
print("B city after restart (t+0,t+4):", b_city, "|", b_city2,flush=True)
print("B log:", sh("adb logcat -d | grep -iE 'kami_city|cityfix|CityFix' | tail -25").strip(),flush=True)
shot("B_after_repair")
ok = bool(a_city3) and bool(b_city2) and not re.search(r"[0-9]+\.[0-9]+\u00b0", a_city3) and not re.search(r"[0-9]+\.[0-9]+\u00b0", b_city2)
print("RESULT:", "PASS" if ok else "FAIL", "A=",a_city3,"B=",b_city2,flush=True)
