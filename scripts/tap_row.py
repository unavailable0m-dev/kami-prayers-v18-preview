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
def tap(n,why):
    print(f"-- tap [{why}] '{(n['text'] or n['desc'])[:40]}' at {n['x']},{n['y']}",flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(4)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def resumed(): 
    o=sh("adb shell dumpsys activity activities | grep -m3 -E 'mResumedActivity|topResumedActivity'")
    return o.strip()


def setup_flow(ns, tag):
    if not find(ns, r"خلّينا نضبط المواقيت"): return False
    print("setup screen: completing",flush=True)
    loc=find(ns, r"^استخدم موقعي$")
    if loc: tap(loc,"use-my-location"); ns=nodes(dump(tag+"_s1")); shot(tag+"_setup1")
    cm=find(ns, r"اختيار طريقة الحساب")
    if cm: tap(cm,"calc-picker"); ns=nodes(dump(tag+"_s2")); shot(tag+"_setup2")
    print("picker labels:",labels(ns)[:14],flush=True)
    opt=find(ns, r"(الهيئة المصرية|رابطة العالم|أم القرى|Egyptian|University of Islamic|Muslim World League|كراتشي)")
    if not opt:
        cands=[n for n in ns if (n["text"] or "").strip() and n["y"]>700 and "اختيار" not in (n["text"] or "")]
        opt=cands[0] if cands else None
    if opt: tap(opt,"calc-option")
    ns=nodes(dump(tag+"_s3")); shot(tag+"_setup3")
    print("after picker:",labels(ns)[:14],flush=True)
    ok=find(ns, r"تأكيد وفتح التطبيق")
    if ok: tap(ok,"confirm-setup"); time.sleep(7)
    ns=nodes(dump(tag+"_s4")); shot(tag+"_setup4")
    print("after setup:",labels(ns)[:12],flush=True)
    return True

ok=False
for attempt in range(1,4):
    print(f"=== attempt {attempt}",flush=True)
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(2)
    sh("adb logcat -c")
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    time.sleep(9)
    ns=nodes(dump(f"a{attempt}_launch")); print("launch:",labels(ns)[:8],flush=True); shot(f"attempt{attempt}_1_launch")
    for k in range(5):
        skip=find(ns,r"(المتابعة بدون الصلاحية|تخطي|ليس الآن|المتابعة|التالي|ابدأ|تم)")
        if not skip: break
        print("onboarding tap:",(skip["text"] or skip["desc"])[:40],flush=True)
        sh(f"adb shell input tap {skip['x']} {skip['y']}"); time.sleep(4)
        ns=nodes(dump(f"a{attempt}_onb{k}")); print("after onboarding:",labels(ns)[:10],flush=True); shot(f"attempt{attempt}_1b_onb{k}")
    setup_flow(ns, f"a{attempt}")
    ns=nodes(dump(f"a{attempt}_post_setup"))
    tab=find(ns,r"^(الإعدادات|الاعدادات|Settings)$")
    if not tab:
        time.sleep(4); ns=nodes(dump(f"a{attempt}_launch2")); tab=find(ns,r"^(الإعدادات|الاعدادات|Settings)$")
    if not tab: print("no settings tab",flush=True); continue
    tap(tab,"settings-tab"); ns=nodes(dump(f"a{attempt}_settings")); print("settings:",labels(ns)[:12],flush=True); shot(f"attempt{attempt}_2_settings")
    about=find(ns,r"عن التطبيق")
    if not about:
        sh("adb shell input swipe 540 1600 540 700 300"); time.sleep(3); ns=nodes(dump(f"a{attempt}_settings2")); about=find(ns,r"عن التطبيق")
    if not about: print("no about row",flush=True); continue
    tap(about,"about"); ns=nodes(dump(f"a{attempt}_about")); print("about:",labels(ns)[:15],flush=True); shot(f"attempt{attempt}_3_about")
    row=find(ns,r"التحقق من وجود تحديث")
    if not row:
        for k in range(3):
            sh("adb shell input swipe 540 1700 540 900 300"); time.sleep(2)
            ns=nodes(dump(f"a{attempt}_about_s{k}")); row=find(ns,r"التحقق من وجود تحديث")
            if row: break
    if not row:
        print("ROW NOT FOUND on About screen",flush=True); continue
    print("ROW FOUND",flush=True)
    tap(row,"update-row"); time.sleep(6); shot(f"attempt{attempt}_4_after_tap")
    r=resumed(); print("resumed:",r,flush=True)
    log=sh("adb logcat -d -s KAMI_UPD:* ActivityTaskManager:I | tail -20"); print(log,flush=True)
    open(f"{OUT}/attempt{attempt}_resumed.txt","w").write(r+"\n\n"+log)
    if "UpdateActivity" in r:
        ok=True; shot("SUCCESS_update_screen"); break
print("RESULT:", "PASS tap opened UpdateActivity" if ok else "FAIL",flush=True)
sys.exit(0 if ok else 1)
