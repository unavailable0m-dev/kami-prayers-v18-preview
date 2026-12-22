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
        out.append(dict(x=(x1+x2)//2,y=(y1+y2)//2,text=(t.group(1) if t else "")))
    return out
for i in range(18):
    ns=nodes(dump(f"d{i}"))
    labs=[n["text"][:30] for n in ns if n["text"]]
    print(i, labs[:6], flush=True)
    hit=[n for n in ns if n["text"]=="لاحقًا"]
    if hit:
        sh(f"adb exec-out screencap -p > {OUT}/21_update_dialog.png")
        print("RESULT: update dialog shown, tapping لاحقًا", flush=True)
        sh(f"adb shell input tap {hit[0]['x']} {hit[0]['y']}")
        time.sleep(3)
        break
    time.sleep(6)
