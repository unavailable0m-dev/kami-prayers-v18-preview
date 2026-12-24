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


def exact_btn(ns, texts):
    for t in texts:
        for n in ns:
            if (n["text"] or "").strip()==t or (n["desc"] or "").strip()==t: return n
    for n in ns:
        lab=(n["text"] or n["desc"]).strip()
        if lab and len(lab)<30 and any(t in lab for t in texts): return n
    return None

def dismiss(ns, tag):
    for k in range(6):
        anr=exact_btn(ns,["Wait","انتظار","Close app"])
        if anr:
            print("ANR dialog:",(anr["text"] or anr["desc"])[:20],flush=True)
            sh(f"adb shell input tap {anr['x']} {anr['y']}"); time.sleep(3); ns=nodes(dump(tag+f"_anr{k}")); continue
        b=exact_btn(ns,["المتابعة بدون الصلاحية","تخطي","ليس الآن","التالي","تم"])
        if not b: break
        print("onboarding button:",(b["text"] or b["desc"])[:30],flush=True)
        sh(f"adb shell input tap {b['x']} {b['y']}"); time.sleep(4)
        ns=nodes(dump(tag+f"_dis{k}")); shot(tag+f"_dis{k}")
    return ns

def setup_flow(ns, tag):
    if not find(ns, r"خلّينا نضبط المواقيت"): return False
    print("setup screen: completing",flush=True)
    loc=find(ns, r"^استخدم موقعي$")
    if loc:
        sh("adb emu geo fix 31.0019 30.7885"); time.sleep(2)
        tap(loc,"use-my-location"); ns=nodes(dump(tag+"_s1")); shot(tag+"_setup1")
    if find(ns, r"لسه مختارتش المدينة"):
        c=find(ns, r"اختيار المدينة")
        if c:
            tap(c,"city-picker"); ns=nodes(dump(tag+"_c1")); shot(tag+"_city1")
            print("city labels:",labels(ns)[:16],flush=True)
            pick=find(ns, r"(Tanta|طنطا|Cairo|القاهرة|Alexandria|الإسكندرية)")
            if not pick:
                cands=[n for n in ns if (n["text"] or "").strip() and len(n["text"])>2 and n["y"]>380]
                pick=cands[0] if cands else None
            if pick:
                tap(pick,"city-option"); ns=nodes(dump(tag+"_c2")); shot(tag+"_city2")
                print("after city:",labels(ns)[:14],flush=True)
            if find(ns, r"^(تأكيد|موافق|تم)$"):
                tap(find(ns, r"^(تأكيد|موافق|تم)$"),"city-confirm"); ns=nodes(dump(tag+"_c3"))
    cm=find(ns, r"اختيار طريقة الحساب")
    if cm and find(ns, r"لسه مختارتش طريقة الحساب"):
        tap(cm,"calc-picker"); ns=nodes(dump(tag+"_s2")); shot(tag+"_setup2")
        print("picker labels:",labels(ns)[:14],flush=True)
        opt=find(ns, r"(Egyptian General Authority|Egyptian|الهيئة المصرية)")
        if not opt: opt=find(ns, r"(أم القرى|Muslim World League)")
        if opt: tap(opt,"calc-option")
        ns=nodes(dump(tag+"_s3")); shot(tag+"_setup3")
        print("after picker:",labels(ns)[:14],flush=True)
    ok=find(ns, r"تأكيد وفتح التطبيق")
    if ok: tap(ok,"confirm-setup"); time.sleep(8)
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
    ns=dismiss(ns,f"a{attempt}_launch")
    print("after onboarding:",labels(ns)[:10],flush=True)
    setup_flow(ns, f"a{attempt}")
    ns=dismiss(nodes(dump(f"a{attempt}_post_setup0")), f"a{attempt}_post")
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
