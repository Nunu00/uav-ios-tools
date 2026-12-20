# -*- coding: utf-8 -*-
import os, re, glob, subprocess, json
BASE = r"C:\Antigravity\REDFLY\progetto\_estrazione"
INV = r"C:\Antigravity\REDFLY\progetto\inventario"
def cnt(data, pats):
    return {p: data.count(p.encode()) for p in pats}
pats = ["AppGuard", "appguard", "APPGUARD", "appGuard", "com.dji.appguard", "DJIAppGuard",
        "AppGuardSDK", "app_guard", "AppGuardKit", "guard", "Guard"]
# 1) nomi file
names = []
for root, dirs, files in os.walk(os.path.join(BASE, "apk")):
    for n in dirs + files:
        if "guard" in n.lower(): names.append(os.path.join(root, n).replace(BASE, ""))
print("APK nomi file/dir con 'guard':", names)
names_ios = []
for root, dirs, files in os.walk(os.path.join(BASE, "ipa")):
    for n in dirs + files:
        if "guard" in n.lower(): names_ios.append(os.path.join(root, n).replace(BASE, ""))
print("IPA nomi file/dir con 'guard':", names_ios)
# 2) manifesto
xml = open(os.path.join(INV, "01b_apk-AndroidManifest.xml"), encoding="utf-8").read()
print("manifesto guard/AppGuard:", {p: len(re.findall(p, xml, re.I)) for p in ["AppGuard", "appguard", "guard"]})
for l in xml.splitlines():
    if "guard" in l.lower(): print("  MANIFEST:", l.strip()[:240])
# 3) DEX binari
print("\nDEX:")
for f in sorted(glob.glob(os.path.join(BASE, "apk", "*.dex"))):
    d = open(f, "rb").read(); c = cnt(d, pats)
    if any(c.values()): print(" ", os.path.basename(f), c)
# 4) .so binari (solo conteggio AppGuard/appguard)
print("\n.so con AppGuard/appguard:")
for f in sorted(glob.glob(os.path.join(BASE, "apk", "lib", "arm64-v8a", "*.so"))):
    d = open(f, "rb").read(); c = cnt(d, ["AppGuard", "appguard"])
    if any(c.values()): print(" ", os.path.basename(f), c)
# 5) assets/res nomi+contenuto testuale limitato: solo nomi
print("\nassets con guard:", [x for x in glob.glob(os.path.join(BASE, "apk", "assets", "**", "*"), recursive=True) if "guard" in x.lower()][:20])
# 6) iOS: binario principale + framework (conteggio)
print("\nIPA binari:")
for f in [os.path.join(BASE, "ipa", "Payload", "DJI Fly.app", "DJI Fly")]:
    print(" ", f, cnt(open(f, "rb").read(), pats))
for f in sorted(glob.glob(os.path.join(BASE, "ipa", "Payload", "DJI Fly.app", "Frameworks", "*", "*"))):
    if os.path.isfile(f):
        c = cnt(open(f, "rb").read(), ["AppGuard", "appguard"])
        if any(c.values()): print(" ", f.replace(BASE, ""), c)
# 7) strings su .so principali DJI (sdk_jni, native-lib, uav_video_jni) per contesto guard
for so in ["libnative-lib.so", "libsdk_jni.so", "libuav_video_jni.so", "libredfly_mods.so"]:
    out = subprocess.run(["strings", "-n", "5", os.path.join(BASE, "apk", "lib", "arm64-v8a", so)], capture_output=True, text=True).stdout
    hits = [l for l in out.splitlines() if "guard" in l.lower()][:25]
    print(f"\n{so} strings guard ({len(hits)}):", hits)
# 8) altre protezioni comuni: packer / dexprotector / jiagu / bangcle / ijiami / vmp / secneo / aliyun / tencent
print("\nAltre firme packer/protezione (nomi file):")
for root, dirs, files in os.walk(os.path.join(BASE, "apk")):
    for n in dirs + files:
        low = n.lower()
        if any(k in low for k in ["jiagu", "bangcle", "ijiami", "dexprotector", "secneo", "vmp", "stub", "protect", "shell", "qihoo", "360"]):
            print(" ", os.path.join(root, n).replace(BASE, ""))
xml_all = xml.lower()
print("manifesto: stub/jiagu/protect:", {k: xml_all.count(k) for k in ["stub", "jiagu", "protect", "shell"]})
