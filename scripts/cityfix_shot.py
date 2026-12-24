import re, subprocess, time, os
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"; PP=DIR+"/prayer_times_prefs.xml"; REF=DIR+"/kami_widget_glass.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1")); return m.group(1) if m else None
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(3)
xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
     "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
     "    <string name=\"key_city_name\">"+BAD+"</string>\n"
     "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
owner=sh(f"adb shell stat -c '%u:%g' {REF} 2>/dev/null").strip()
ctx=sh(f"adb shell ls -Z {REF} 2>/dev/null").split()
if owner: sh(f"adb shell chown {owner} {PP}")
sh(f"adb shell chmod 660 {PP}")
if ctx: sh(f"adb shell chcon {ctx[0]} {PP} 2>/dev/null || true")
print("wrote:", sh(f"adb shell ls -l {PP}").strip()[:120], "city:", city(),flush=True)
sh("adb shell am force-stop com.kami.prayers"); time.sleep(2); sh("adb logcat -c")
sh("adb shell am start -W -n com.kami.prayers/com.example.MainActivity 2>&1 | tail -2")
for i in range(4):
    time.sleep(6)
    sh("adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml out/ui_card.xml >/dev/null 2>&1")
    x=open('out/ui_card.xml',encoding='utf-8',errors='replace').read() if os.path.exists('out/ui_card.xml') else ''
    labels=[t for t in re.findall(r'text="([^"]+)"',x)]
    print(i,"labels:",labels[:12],flush=True)
    sh(f"adb exec-out screencap -p > out/card{i}.png")
print("stored city now:", city(),flush=True)
print("KAMI_CITY:", sh("adb logcat -d | grep -i kami_city | tail -4").strip(),flush=True)
