# -*- coding: utf-8 -*-
import os, glob, re
from loguru import logger; logger.remove()
from androguard.core.dex import DEX
BASE = r"C:\Antigravity\REDFLY\progetto\_estrazione"
# header DEX
for f in sorted(glob.glob(os.path.join(BASE, "apk", "*.dex"))):
    d = open(f, "rb").read(64)
    print(os.path.basename(f), "magic:", d[:8], "checksum:", d[8:12].hex(), "file_size_hdr:", int.from_bytes(d[32:36], "little"))
# classi *Guard* / *App* / signature / verify / root / tamper
seen = set()
for f in sorted(glob.glob(os.path.join(BASE, "apk", "*.dex"))):
    dx = DEX(open(f, "rb").read())
    for c in dx.get_classes_names():
        if re.search(r"Guard|Tamper|RootDetect|SignatureVerify|AppVerify|Integrity", c, re.I) and c not in seen:
            seen.add(c); print("CLASSE:", os.path.basename(f), c)
    # string pool guard
    for s in dx.get_strings():
        if "guard" in s.lower() and "cxa_guard" not in s and "PropellerGuard" not in s and "guardada" not in s.lower() and "guardar" not in s.lower():
            print("  STRING:", os.path.basename(f), repr(s)[:200])
print("--- Application / launcher ---")
xml = open(r"C:\Antigravity\REDFLY\progetto\inventario\01b_apk-AndroidManifest.xml", encoding="utf-8").read()
for pat in ["DJIApplication", "DJIPureLaunch", "application"]:
    for m in re.finditer(pat, xml):
        print(pat, "->", xml[max(0, m.start()-120):m.start()+260].replace("\n", " ")[:380]); break
# contesto 'guard' nel manifesto (2 occorrenze)
for m in re.finditer(r"guard", xml, re.I):
    print("MANIFEST guard @", m.start(), repr(xml[max(0, m.start()-100):m.start()+120]))
# classes23 = mod?
dx = DEX(open(os.path.join(BASE, "apk", "classes23.dex"), "rb").read())
print("classes23 classi sample:", dx.get_classes_names()[:40])
print("classes23 classi redfly:", [c for c in dx.get_classes_names() if "redfly" in c.lower()][:40])
print("classes23 n:", len(dx.get_classes_names()))
