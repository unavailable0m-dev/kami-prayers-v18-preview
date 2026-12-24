import re, subprocess, time, os, sys
OUT="out"; os.makedirs(OUT, exist_ok=True)
DIR="/data/user/0/com.kami.prayers/shared_prefs"
PP=DIR+"/prayer_times_prefs.xml"
REF=DIR+"/kami_widget_glass.xml"
BAD="31.03\u00b0, 31.18\u00b0"
def sh(c): return subprocess.run(c, shell=True, text=True, capture_output=True).stdout
def city():
    m=re.search(r'name="key_city_name">([^<]*)<', sh(f"adb shell cat {PP} 2>&1"))
    return m.group(1) if m else None
def shot(n): sh(f"adb exec-out screencap -p > {OUT}/{n}.png")
def write_prefs(label):
    xml=("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
         "    <boolean name=\"prayer_setup_confirmed_v1\" value=\"true\" />\n"
         "    <string name=\"key_city_name\">"+label+"</string>\n"
         "    <string name=\"key_calc_method\">EGYPTIAN</string>\n</map>\n")
    open('/tmp/pw.xml','w',encoding='utf-8').write(xml)
    sh("adb push /tmp/pw.xml /sdcard/pw.xml >/dev/null 2>&1")
    sh(f"adb shell \"cp /sdcard/pw.xml {PP}\"")
    owner=sh(f"adb shell stat -c '%u:%g' {REF} 2>/dev/null").strip()
    ctx=sh(f"adb shell ls -Z {REF} 2>/dev/null").split()
    if owner: sh(f"adb shell chown {owner} {PP}")
    sh(f"adb shell chmod 660 {PP}")
    if ctx: sh(f"adb shell chcon {ctx[0]} {PP} 2>/dev/null || true")
    print("   wrote:", sh(f"adb shell ls -lZ {PP} 2>&1").strip()[:150],flush=True)
def restart_and_read(tag):
    sh("adb shell am force-stop com.kami.prayers"); time.sleep(3)
    sh("adb logcat -c")
    sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
    time.sleep(12)
    v=city(); print(f"{tag} stored city:", v,flush=True)
    print(f"{tag} log:", sh("adb logcat -d | grep -iE 'kami_city' | tail -6").strip(),flush=True)
    shot(tag)
    return v

print("version:", sh("adb shell dumpsys package com.kami.prayers | grep -m1 versionName").strip(),flush=True)
sh("adb root"); time.sleep(3); sh("adb wait-for-device"); time.sleep(4)
sh("adb shell svc wifi enable"); sh("adb shell svc data enable")
sh("adb shell settings put global airplane_mode_on 0"); time.sleep(1)
sh("adb shell monkey -p com.kami.prayers -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1"); time.sleep(10)

write_prefs("Cairo, Egypt")
a=restart_and_read("A")
write_prefs(BAD)
b=restart_and_read("B")
sh("adb shell svc wifi disable"); sh("adb shell svc data disable")
sh("adb shell settings put global airplane_mode_on 1"); time.sleep(2)
write_prefs(BAD)
c=restart_and_read("C")
ok = all(v and not re.search(r"[0-9]+\.[0-9]+\u00b0", v) for v in (b,c))
print("RESULT:", "PASS" if ok else "FAIL", "A=",a,"B=",b,"C=",c,flush=True)
