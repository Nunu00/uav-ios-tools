# -*- coding: utf-8 -*-
"""Fase 1 - Inventario SOLO LETTURA degli originali. Estrae in _estrazione/."""
import zipfile, hashlib, os, json, plistlib, struct, subprocess, sys
from collections import Counter, defaultdict
SRC = r"C:\Antigravity\REDFLY"
OUT = r"C:\Antigravity\REDFLY\progetto\_estrazione"
INV = r"C:\Antigravity\REDFLY\progetto\inventario"
os.makedirs(OUT, exist_ok=True); os.makedirs(INV, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest().upper()

def zip_inventory(path, dest):
    z = zipfile.ZipFile(path)
    infos = z.infolist()
    rows = []
    for i in infos:
        rows.append({"name": i.filename, "size": i.file_size, "compressed": i.compress_size,
                     "crc": f"{i.CRC:08X}", "date": str(i.date_time), "method": i.compress_type})
    rows.sort(key=lambda r: r["name"])
    with open(os.path.join(INV, os.path.basename(path) + ".zip-list.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    z.extractall(dest)
    return rows, z

def top(path, depth=2, maxn=200):
    out = []
    for root, dirs, files in os.walk(path):
        rel = os.path.relpath(root, path)
        d = 0 if rel == "." else rel.count(os.sep) + 1
        if d > depth: dirs[:] = []; continue
        out.append((rel, len(dirs), len(files), sum(os.path.getsize(os.path.join(root, x)) for x in files if os.path.isfile(os.path.join(root, x)))))
        if len(out) >= maxn: break
    return out

# ---------- APK ----------
apk = os.path.join(SRC, "redfly.apk")
apk_rows, _ = zip_inventory(apk, os.path.join(OUT, "apk"))
print(f"APK entries: {len(apk_rows)}  sha256={sha256(apk)}")
print("APK top dirs:")
for r in top(os.path.join(OUT, "apk"), 1, 60): print(" ", r)
print("APK META-INF:", [r["name"] for r in apk_rows if r["name"].startswith("META-INF/")][:40])
print("APK lib abis:", sorted({r["name"].split("/")[1] for r in apk_rows if r["name"].startswith("lib/")}))
print("APK dex:", [(r["name"], r["size"]) for r in apk_rows if r["name"].endswith(".dex")])
print("APK assets count:", sum(1 for r in apk_rows if r["name"].startswith("assets/")))
print("APK res count:", sum(1 for r in apk_rows if r["name"].startswith("res/")))

# ---------- IPA ----------
ipa = os.path.join(SRC, "com.dji.golite_v1.21.18_und3fined.ipa")
ipa_rows, _ = zip_inventory(ipa, os.path.join(OUT, "ipa"))
print(f"\nIPA entries: {len(ipa_rows)}  sha256={sha256(ipa)}")
print("IPA top dirs:")
for r in top(os.path.join(OUT, "ipa"), 2, 80): print(" ", r)
apps = [d for d in os.listdir(os.path.join(OUT, "ipa", "Payload")) if d.endswith(".app")]
print("IPA .app dirs:", apps)
for a in apps:
    appdir = os.path.join(OUT, "ipa", "Payload", a)
    print(f"  {a}: Frameworks={os.listdir(os.path.join(appdir,'Frameworks')) if os.path.isdir(os.path.join(appdir,'Frameworks')) else 'NESSUNA'}")
    print(f"       _CodeSignature={os.listdir(os.path.join(appdir,'_CodeSignature')) if os.path.isdir(os.path.join(appdir,'_CodeSignature')) else 'NESSUNA'}")
    print(f"       PlugIns={os.listdir(os.path.join(appdir,'PlugIns')) if os.path.isdir(os.path.join(appdir,'PlugIns')) else 'NESSUNA'}")
    print(f"       top-level files={sorted(f for f in os.listdir(appdir) if os.path.isfile(os.path.join(appdir,f)))[:40]}")
print("IPA root extra:", [r["name"] for r in ipa_rows if not r["name"].startswith("Payload/")][:30])
