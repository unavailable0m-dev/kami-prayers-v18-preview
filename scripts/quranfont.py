# Open the mushaf tab and a surah, and screenshot the verses to check the Uthmani face.
import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
PKG="com.kami.prayers"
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
        k=re.search(r'clickable="([^"]*)"', s)
        out.append(dict(x1=x1,y1=y1,x2=x2,y2=y2,cx=(x1+x2)//2,cy=(y1+y2)//2,
                        text=(t.group(1) if t else ""),desc=(d.group(1) if d else ""),
                        clk=(k.group(1)=="true" if k else False)))
    return out
def clear_sys(ns):
    for n in ns:
        hay=(n["desc"] or "")+" "+(n["text"] or "")
        if "isn't responding" in hay or "يستجيب" in hay or "Close app" in hay:
            pass
    w=find(ns,"Wait","انتظار")
    if w:
        sh("adb shell input tap %d %d"%(w["cx"],w["cy"])); time.sleep(2); return True
    return False

def find(ns,*w):
    for n in ns:
        hay=(n["desc"] or "")+" "+(n["text"] or "")
        if any(x in hay for x in w): return n
    return None
def shot(n): sh("adb exec-out screencap -p > %s/%s.png"%(OUT,n)); return os.path.getsize("%s/%s.png"%(OUT,n))
notes=[]
def note(s): notes.append(s); print(s, flush=True)

sh("adb root"); sh("adb wait-for-device")
for _ in range(80):
    if sh("adb shell getprop sys.boot_completed 2>/dev/null").strip()=="1": break
    time.sleep(3)
note("boot completed")
sh("adb shell settings put global hide_error_dialogs 1")
sh("adb shell pm disable-user --user 0 com.google.android.calendar >/dev/null 2>&1")
sh("adb shell input keyevent 4"); time.sleep(2)
note(sh("adb install -r -g test/app3.apk").strip()[-60:])
DIR="/data/user/0/com.kami.prayers/shared_prefs"
open('/tmp/pw.xml','w',encoding='utf-8').write(
    "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
    "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
    "    <int name=\"key_calc_method\" value=\"1\" />\n"
    "    <string name=\"key_city_name\">Mecca, Saudi Arabia</string>\n</map>\n")
sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1"); sh("adb shell mkdir -p "+DIR)
sh('adb shell "cp /sdcard/pw.xml %s/prayer_times_prefs.xml"' % DIR)
sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/prayer_times_prefs.xml" % DIR)
sh("adb shell chmod 660 %s/prayer_times_prefs.xml" % DIR)
open('/tmp/gw.xml','w',encoding='utf-8').write(
    "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
    "    <boolean name=\"explained\" value=\"true\" />\n</map>\n")
sh("adb push /tmp/gw.xml /sdcard/gw.xml >/dev/null 2>&1")
sh('adb shell "cp /sdcard/gw.xml %s/kami_glass_access_setup.xml"' % DIR)
sh("adb shell chown $(adb shell stat -c '%%u:%%g' /data/user/0/com.kami.prayers 2>/dev/null) %s/kami_glass_access_setup.xml" % DIR)
sh("adb shell chmod 660 %s/kami_glass_access_setup.xml" % DIR)
sh("adb shell am force-stop "+PKG); time.sleep(2)
sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(14)
for i in range(6):
    xml=dump("pre%d"%i); ns=nodes(xml)
    if clear_sys(ns): continue
    cont=find(ns,"المتابعة بدون الصلاحية")
    if cont:
        sh("adb shell input tap %d %d"%(cont["cx"],cont["cy"])); time.sleep(3); continue
    if find(ns,"مواقيت الصلاة","المصحف"): break
    sh("adb shell am start -n %s/com.example.MainActivity"%PKG); time.sleep(8)
xml=dump("app"); ns=nodes(xml)
note("app: %s"%"; ".join((n["desc"] or n["text"])[:18] for n in ns if (n["text"] or n["desc"]))[:200])
# the mushaf tab is the second bar slot from the left in RTL: its label is المصحف
tab=find(ns,"المصحف")
if tab:
    note("mushaf tab at %d,%d"%(tab["cx"],tab["cy"]))
    sh("adb shell input tap %d %d"%(tab["cx"],tab["cy"])); time.sleep(6)
else:
    note("mushaf tab not found")
xml=dump("list"); ns=nodes(xml); shot("q1_list")
note("list: %s"%"; ".join((n["desc"] or n["text"])[:16] for n in ns if (n["text"] or n["desc"]))[:220])
row=find(ns,"سُورَةُ ٱلْفَاتِحَةِ","الفاتحة")
if row:
    sh("adb shell input tap %d %d"%(row["cx"],row["cy"])); time.sleep(6)
    note("opened surah at %d,%d"%(row["cx"],row["cy"]))
else:
    note("first surah row not found")
xml=dump("ayah"); ns=nodes(xml); shot("q2_ayah")
verse=[n for n in ns if n["text"] and len(n["text"])>40]
note("verse nodes: %d"%len(verse))
for v in verse[:3]:
    note("  [%d,%d][%d,%d] %s"%(v["x1"],v["y1"],v["x2"],v["y2"],v["text"][:60]))
note("fonts in use: %s"%sh("adb shell dumpsys window | grep -c ."))
open("%s/notes.txt"%OUT,"w",encoding="utf-8").write("\n".join(notes)+"\n")
open("%s/crash.txt"%OUT,"w").write(sh("adb logcat -d -b crash"))
print("DONE")
