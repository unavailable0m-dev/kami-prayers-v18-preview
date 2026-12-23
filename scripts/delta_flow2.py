import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def dump(tag):
    sh("adb shell uiautomator dump /sdcard/ui.xml"); sh(f"adb pull /sdcard/ui.xml {OUT}/ui_{tag}.xml")
    p=f"{OUT}/ui_{tag}.xml"
    return open(p,encoding="utf-8",errors="replace").read() if os.path.exists(p) else ""
def nodes(xml):
    out=[]
    for m in re.finditer(r"<node[^>]*>", xml):
        s=m.group(0); b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',s)
        if not b: continue
        x1,y1,x2,y2=map(int,b.groups()); t=re.search(r'\btext="([^"]*)"',s)
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else ""),y1=y1,y2=y2,x1=x1,x2=x2))
    return out
def find(ns,txt):
    for n in ns:
        if n["text"] and re.search(txt,n["text"]): return n
def exact(ns,txt):
    for n in ns:
        if n["text"]==txt: return n
def tap(n,why=""):
    print(f"-- tap {why} '{n['text'][:30]}' {n['x']},{n['y']}",flush=True)
    sh(f"adb shell input tap {n['x']} {n['y']}"); time.sleep(4)
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def anr(ns):
    return any("isn't responding" in (n["text"] or "") for n in ns)
def settle(tag, secs=6):
    time.sleep(secs); ns=nodes(dump(tag))
    for _ in range(6):
        if not anr(ns): break
        w=exact(ns,"Wait")
        print("-- ANR, tapping Wait",flush=True)
        if w: tap(w,"wait")
        time.sleep(15); ns=nodes(dump(tag+"a"))
    return ns
def scroll(): sh("adb shell input swipe 540 1800 540 900 400"); time.sleep(3)

ns=settle("s0",20)
print("s0:",[n["text"][:22] for n in ns if n["text"]][:6],flush=True)
# accessibility explainer
for i in range(4):
    if not exact(ns,"المتابعة بدون الصلاحية"): break
    tap(exact(ns,"المتابعة بدون الصلاحية"),"skip-accessibility"); ns=settle(f"acc{i}",6)
# update dialog
for i in range(8):
    if exact(ns,"لاحقًا"):
        shot("21_update_dialog"); print("RESULT: update dialog shown",flush=True)
        tap(exact(ns,"لاحقًا"),"later"); ns=settle("afterlater",8); break
    if find(ns,"خلّينا نضبط المواقيت"): print("RESULT: no dialog on screen",flush=True); break
    time.sleep(6); ns=nodes(dump(f"waitdlg{i}"))
print("after dialog:",[n["text"][:22] for n in ns if n["text"]][:6],flush=True)
# setup
def pick_from(ns, candidates, why):
    for c in candidates:
        n = exact(ns, c) or find(ns, c)
        if n:
            print(f"-- pick {why}: {c}", flush=True)
            tap(n, why)
            return True
    print(f"-- no candidate for {why}: {[x['text'][:24] for x in ns if x['text']][:15]}", flush=True)
    return False

if find(ns,"خلّينا نضبط المواقيت"):
    for attempt in range(3):
        c=find(ns,"اختيار المدينة")
        if not c: break
        tap(c,"city"); ns=settle(f"city{attempt}",6)
        pick_from(ns, ["Cairo, Egypt","Tanta, Egypt","Makkah, Saudi Arabia","Madinah, Saudi Arabia"], "city")
        ns=settle(f"city2_{attempt}",6)
        if find(ns,"اختار المدينة"):
            cancel=exact(ns,"إلغاء")
            if cancel: tap(cancel,"cancel-city")
            ns=settle(f"city3_{attempt}",5)
        if not find(ns,"لسه مختارتش المدينة"):
            break
    m=find(ns,"اختيار طريقة الحساب")
    for attempt in range(3):
        if not m: break
        tap(m,f"method{attempt}"); ns=settle(f"meth{attempt}",6)
        pick_from(ns, ["Egyptian General Authority of Survey","Egyptian","Muslim World League","Umm al-Qura","University of Islamic Sciences, Karachi"], "method")
        ns=settle(f"meth2_{attempt}",6)
        if find(ns,"اختار طريقة الحساب"):
            cancel=exact(ns,"إلغاء")
            if cancel: tap(cancel,"cancel-method")
            ns=settle(f"meth3_{attempt}",5)
        if not find(ns,"لسه مختارتش طريقة الحساب"):
            break
        m=find(ns,"اختيار طريقة الحساب")
    ok=find(ns,"تأكيد وفتح التطبيق")
    if ok:
        tap(ok,"confirm"); ns=settle("confirmed",25)
        print("after confirm:",[n["text"][:22] for n in ns if n["text"]][:8],flush=True)
shot("22_home")
# settings
for i in range(4):
    tab = exact(ns,"الإعدادات") or exact(ns,"الاعدادات")
    if tab:
        print("-- tap settings tab", flush=True); tap(tab,"settings-tab"); ns=settle(f"tab{i}",10)
        if find(ns,"عن التطبيق"): break
        # already on settings?
        if not find(ns,"مواقيت الصلاة"):
            break
    else:
        print("-- settings tab label not found:",[n["text"][:16] for n in ns if n["text"]][:12],flush=True)
        break
print("settings tab:",[n["text"][:22] for n in ns if n["text"]][:10],flush=True)
about=find(ns,"^عن التطبيق$")
for i in range(6):
    if about: break
    scroll(); ns=nodes(dump(f"sc{i}")); about=find(ns,"^عن التطبيق$")
if about:
    tap(about,"about"); ns=settle("about",8); shot("23_about")
    print("about:",[n["text"][:26] for n in ns if n["text"]][:20],flush=True)
    row=find(ns,"التحقق من وجود تحديث")
    if row:
        print("RESULT: about row present",flush=True)
        tap(row,"row"); ns=settle("upd",10); shot("24_update_screen")
        if find(ns,"جارٍ التحقق") or find(ns,"تحديث متاح") or find(ns,"تحديث الآن"):
            print("RESULT: row opened the update screen",flush=True)
        else:
            print("RESULT: row click did not open the update screen; launching the activity directly",flush=True)
            sh("adb shell am start -n com.kami.prayers/com.kami.updater.UpdateActivity --ez auto true")
            ns=settle("upd2",12); shot("24b_update_screen")
    else:
        print("RESULT: about row NOT found",flush=True)
else:
    print("RESULT: about entry NOT found",flush=True)
print("update screen:",[n["text"][:26] for n in ns if n["text"]][:12],flush=True)
# check + install
if not find(ns,"تحديث متاح"):
    b=find(ns,"التحقق من وجود تحديث")
    if b: tap(b,"check"); ns=settle("chk",15); shot("25_after_check")
print("after check:",[n["text"][:26] for n in ns if n["text"]][:12],flush=True)
inst=find(ns,"^تحديث الآن$") or find(ns,"^تحديث$")
if inst:
    print("RESULT: update available",flush=True); tap(inst,"install")
    for i in range(20):
        time.sleep(8); shot(f"26_dl_{i:02d}"); ns=nodes(dump(f"dl{i}"))
        print(i,[n["text"][:20] for n in ns if n["text"]][:8],flush=True)
        p=exact(ns,"Update") or exact(ns,"Install") or exact(ns,"تحديث") or exact(ns,"تثبيت")
        if p:
            tap(p,"installer-confirm"); time.sleep(30); ns=settle("done",5); shot("27_after_install")
            print("after install:",[n["text"][:24] for n in ns if n["text"]][:8],flush=True)
            d=exact(ns,"Done") or exact(ns,"Open") or exact(ns,"تم") or exact(ns,"فتح")
            if d: tap(d,"close")
            break
else:
    print("RESULT: no update offered",flush=True)
print("== end",flush=True)

print("== delta steps", flush=True)
# we should be on the update screen (24_update_screen). tap تحديث الآن
def _exact2(ns, t):
    for n in ns:
        if n["text"] == t: return n
    return None
inst = _exact2(ns, "تحديث الآن") or find(ns, "تحديث الآن")
if not inst:
    ns = nodes(dump("updwait"))
    inst = _exact2(ns, "تحديث الآن") or find(ns, "تحديث الآن")
if inst:
    tap(inst, "update-now")
    ns = settle("progress", 6); shot("25_progress")
    done = False
    for i in range(45):
        ns = nodes(dump(f"dl{i}"))
        labs = [n["text"][:40] for n in ns if n["text"]]
        print(f"dl{i}:", labs[:6], flush=True)
        hit = _exact2(ns, "تثبيت") or _exact2(ns, "تحديث") or _exact2(ns, "Install") or _exact2(ns, "Update")
        if hit and ("installer" in hit.get("pkg", "") or "package" in hit.get("pkg", "") or "permission" in hit.get("pkg", "")):
            shot("26_installer"); tap(hit, "installer"); done = True; break
        if find(ns, "تم تجهيز التحديث") or find(ns, "تم تنزيل النسخة الكاملة"):
            shot(f"25_status_{i}")
        time.sleep(3)
    if not done:
        print("WARN: installer button not seen", flush=True); shot("26_no_installer")
    for i in range(20):
        time.sleep(3)
        code = sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionCode").strip()
        print("versionCode:", code, flush=True)
        if "versionCode=12" in code:
            break
    shot("27_after_install")
else:
    print("ABORT: no update button", flush=True)
print("DELTA DONE", flush=True)
