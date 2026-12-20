# -*- coding: utf-8 -*-
import os, re, subprocess, glob
BASE = r"C:\Antigravity\REDFLY\progetto\_estrazione"; INV = r"C:\Antigravity\REDFLY\progetto\inventario"
def strings(p, n=4):
    return subprocess.run(["strings", "-n", str(n), p], capture_output=True, text=True, errors="replace").stdout.splitlines()
# locali Android: directory res/values-*
vals = sorted({os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(BASE, "apk", "res", "values-*", "*.xml"))})
print("APK res/values-* distinti:", len(vals)); print(vals)
print("APK res totale file:", len(glob.glob(os.path.join(BASE, "apk", "res", "**", "*"), recursive=True)))
# classi top-level redfly da strings classes23 (Lredfly/mods/X; senza $)
cls = set()
for s in strings(os.path.join(BASE, "apk", "classes23.dex")):
    m = re.match(r"Lredfly/mods/([A-Za-z0-9_]+);?$", s.strip())
    if m: cls.add(m.group(1))
print("classes23 classi top-level redfly/mods:", len(cls)); print(sorted(cls))
open(os.path.join(INV, "13_redfly-classes23-top.txt"), "w").write("\n".join(sorted(cls)))
# provider/activity redfly nel manifesto
xml = open(os.path.join(INV, "01b_apk-AndroidManifest.xml"), encoding="utf-8").read()
print("\nmanifesto redfly:")
for l in xml.splitlines():
    if "redfly" in l.lower(): print(" ", l.strip()[:260])
# iOS .lproj
print("\niOS .lproj:", sorted(d for d in os.listdir(os.path.join(BASE, "ipa", "Payload", "DJI Fly.app")) if d.endswith(".lproj")))
print("iOS Watch/:", os.listdir(os.path.join(BASE, "ipa", "Payload", "DJI Fly.app", "Watch")) if os.path.isdir(os.path.join(BASE, "ipa", "Payload", "DJI Fly.app", "Watch")) else "assente")
# iOS: simboli ObjC/Swift sample main binary
st = strings(os.path.join(BASE, "ipa", "Payload", "DJI Fly.app", "DJI Fly"), 6)
print("iOS main strings: DJI/UAV sample:", [s for s in st if s.startswith(("_OBJC_CLASS_$_DJI", "_OBJC_CLASS_$_UAV", "_OBJC_CLASS_$_RedFly"))][:30])
print("iOS main: Swift modules sample:", sorted({s for s in st if s.startswith(("_$s", "_$S"))})[:10])
print("iOS main: AppGuard:", [s for s in st if "guard" in s.lower() and "AppGuard" in s][:5], "| totali guard:", len([s for s in st if "guard" in s.lower()]))
# Android: package-info / kotlin? assets redfly
print("assets con redfly:", [p for p in glob.glob(os.path.join(BASE, "apk", "assets", "**", "*"), recursive=True) if "redfly" in p.lower()][:20])
print("APK root files:", sorted(os.listdir(os.path.join(BASE, "apk")))[:40])
print("APK google/io/kotlin:", [(d, len(os.listdir(os.path.join(BASE, "apk", d)))) for d in ["google", "io", "kotlin"] if os.path.isdir(os.path.join(BASE, "apk", d))])
