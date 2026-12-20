# -*- coding: utf-8 -*-
import os, json, plistlib, struct, re, subprocess, glob
from loguru import logger; logger.remove()
from androguard.core.apk import APK
from androguard.core.dex import DEX
BASE = r"C:\Antigravity\REDFLY\progetto\_estrazione"; INV = r"C:\Antigravity\REDFLY\progetto\inventario"
def w(n, t):
    open(os.path.join(INV, n), "w", encoding="utf-8").write(t if isinstance(t, str) else json.dumps(t, indent=1, ensure_ascii=False, default=str)); print(">>", n)
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace"); return (r.stdout + r.stderr).strip()

# --- Mach-O corretto ---
def ver(raw): return f"{raw>>16}.{(raw>>8)&0xff}.{raw&0xff}"
def macho(path):
    d = open(path, "rb").read(1 << 20)
    if d[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
        nfat = struct.unpack_from(">I", d, 4)[0]; out = {"fat": True, "slices": []}
        for i in range(nfat):
            cpu, sub, off, size, al = struct.unpack_from(">IIIII", d, 8 + i * 20)
            out["slices"].append(parse(d, off, cpu)); out["slices"][-1]["size"] = size
        return out
    return {"fat": False, **parse(d, 0, struct.unpack_from("<I", d, 4)[0])}
def parse(d, off, cpu):
    is64 = True; ncmds = struct.unpack_from("<I", d, off + 16)[0]; p = off + 32; cmds = {}
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, p)
        if cmd == 0x21: cmds["LC_ENCRYPTION_INFO"] = dict(zip(["cryptoff", "cryptsize", "cryptid"], struct.unpack_from("<III", d, p + 8)))
        elif cmd == 0x2C: cmds["LC_ENCRYPTION_INFO_64"] = dict(zip(["cryptoff", "cryptsize", "cryptid", "pad"], struct.unpack_from("<IIII", d, p + 8)))
        elif cmd == 0x32:
            plat, mn, sdk, nt = struct.unpack_from("<IIII", d, p + 8)
            cmds["LC_BUILD_VERSION"] = {"platform": plat, "minos": ver(mn), "sdk": ver(sdk), "ntools": nt}
        elif cmd == 0x1D: cmds["LC_CODE_SIGNATURE"] = {"dataoff": struct.unpack_from("<I", d, p + 8)[0], "datasize": struct.unpack_from("<I", d, p + 12)[0]}
        elif cmd == 0x24: cmds["LC_UUID"] = d[p+8:p+24].hex()
        p += size
    return {"offset": off, "cputype": cpu, "cputype_hex": hex(cpu), "ncmds": ncmds, "cmds": cmds}
app = os.path.join(BASE, "ipa", "Payload", "DJI Fly.app")
targets = [os.path.join(app, "DJI Fly")]
for fw in sorted(os.listdir(os.path.join(app, "Frameworks"))):
    inner = os.path.join(app, "Frameworks", fw, fw[:-10]) if fw.endswith(".framework") else None
    if inner and os.path.isfile(inner): targets.append(inner)
    elif os.path.isfile(os.path.join(app, "Frameworks", fw)): targets.append(os.path.join(app, "Frameworks", fw))
for a in sorted(os.listdir(os.path.join(app, "PlugIns"))):
    ap = os.path.join(app, "PlugIns", a)
    for f in os.listdir(ap):
        if os.path.isfile(os.path.join(ap, f)) and not f.endswith((".plist", ".car", ".storyboardc")): targets.append(os.path.join(ap, f))
res = [{"path": t.replace(BASE, ""), "size": os.path.getsize(t), "macho": macho(t)} for t in targets]
w("03_ipa-macho.json", res)
for r in res:
    m = r["macho"]; enc = (m.get("cmds") or {}).get("LC_ENCRYPTION_INFO_64") or (m.get("cmds") or {}).get("LC_ENCRYPTION_INFO")
    print(r["path"], r["size"], "fat" if m.get("fat") else "thin", "cpu", m.get("cputype_hex"), "enc", enc, "build", (m.get("cmds") or {}).get("LC_BUILD_VERSION"), "sig", (m.get("cmds") or {}).get("LC_CODE_SIGNATURE"))

# --- Info.plist dettagli iOS ---
info = plistlib.load(open(os.path.join(app, "Info.plist"), "rb"))
w("05_ipa-Info-dettaglio.json", {k: info.get(k) for k in ["UIBackgroundModes", "UIRequiredDeviceCapabilities", "UISupportedInterfaceOrientations",
    "UISupportedInterfaceOrientations~ipad", "CFBundleLocalizations", "CFBundleDevelopmentRegion", "CFBundleDocumentTypes",
    "UISupportedExternalAccessoryProtocols", "UAVStartupExternalControllerAccessoryProtocols", "WiFiAwareServices", "NSBonjourServices",
    "NSAccessorySetupKitSupports", "UIApplicationSceneManifest", "CFBundleIcons", "UIFileSharingEnabled", "LSSupportsOpeningDocumentsInPlace",
    "NSAppTransportSecurity", "DTPlatformVersion", "DTSDKName", "DTXcode", "DTXcodeBuild", "DTPlatformBuild", "DTSDKBuild", "BuildMachineOSBuild"]})
print("app subdirs:", sorted(d for d in os.listdir(app) if os.path.isdir(os.path.join(app, d)))[:120])
print("n app subdirs:", sum(1 for d in os.listdir(app) if os.path.isdir(os.path.join(app, d))))
# framework Info.plist
fwinfo = []
for fw in sorted(os.listdir(os.path.join(app, "Frameworks"))):
    ip = os.path.join(app, "Frameworks", fw, "Info.plist")
    if os.path.isfile(ip):
        try: fwinfo.append({fw: {k: plistlib.load(open(ip, "rb")).get(k) for k in ["CFBundleIdentifier", "CFBundleShortVersionString", "CFBundleVersion", "MinimumOSVersion"]}})
        except Exception as e: fwinfo.append({fw: {"err": str(e)}})
    else: fwinfo.append({fw: {"Info.plist": "ASSENTE"}})
w("06_ipa-frameworks-plist.json", fwinfo)
for a in sorted(os.listdir(os.path.join(app, "PlugIns"))):
    ip = os.path.join(app, "PlugIns", a, "Info.plist")
    print("appex", a, plistlib.load(open(ip, "rb")) if os.path.isfile(ip) else "no plist")

# --- Certificato APK (openssl pkcs7) ---
print("=== openssl DJIV6.RSA ===")
print(run(["openssl", "pkcs7", "-inform", "DER", "-in", os.path.join(BASE, "apk", "META-INF", "DJIV6.RSA"), "-print_certs", "-text", "-noout"])[:3000])
w("07_apk-cert-openssl.txt", run(["openssl", "pkcs7", "-inform", "DER", "-in", os.path.join(BASE, "apk", "META-INF", "DJIV6.RSA"), "-print_certs", "-text", "-noout"]))
print("MANIFEST.MF head:"); print(open(os.path.join(BASE, "apk", "META-INF", "MANIFEST.MF"), encoding="utf-8", errors="replace").read(1500))
apk = APK(r"C:\Antigravity\REDFLY\redfly.apk")
for c in apk.get_certificates_v1():
    print("cert v1:", {a: getattr(c, a, None) for a in ["subject", "issuer", "serial_number", "signature_alg", "valid_from", "valid_to", "sha1", "sha256", "md5", "fingerprint"] if hasattr(c, a)})
print("cert v2:", [(getattr(c, 'subject', None), getattr(c, 'sha256', None)) for c in apk.get_certificates_v2()])
print("cert v3:", [(getattr(c, 'subject', None), getattr(c, 'sha256', None)) for c in apk.get_certificates_v3()])

# --- Marker RedFly nel manifesto + dex strings ---
xml = open(os.path.join(INV, "01b_apk-AndroidManifest.xml"), encoding="utf-8").read()
for pat in ["redfly", "RedFly", "REDFLY", "und3fined", "mod"]:
    print(f"manifest marker {pat}: {len(re.findall(pat, xml, re.I))} occorrenze")
    for line in xml.splitlines():
        if pat.lower() in line.lower(): print("   ", line.strip()[:220])
w("08_apk-manifest-marker-redfly.txt", "\n".join(l for l in xml.splitlines() if "redfly" in l.lower() or "und3fined" in l.lower()))
# dex class count
total = 0; prefixes = {}
for dexname in sorted(os.listdir(os.path.join(BASE, "apk"))):
    if dexname.endswith(".dex"):
        dx = DEX(open(os.path.join(BASE, "apk", dexname), "rb").read())
        cls = dx.get_classes_names(); total += len(cls)
        for c in cls:
            pre = c.split("/")[1] if c.startswith("L") and "/" in c[1:] else "?"
            prefixes[pre] = prefixes.get(pre, 0) + 1
        print(dexname, len(cls), "classi")
print("DEX classi totali:", total)
print("top prefix:", sorted(prefixes.items(), key=lambda x: -x[1])[:25])
print("classi redfly:", [c for c in [] ])
w("09_apk-dex-prefix.json", sorted(prefixes.items(), key=lambda x: -x[1]))
# strings dex: redfly / und3fined / http
import subprocess as sp
for dexname in ["classes.dex", "classes2.dex"]:
    pass
# grep binario su tutti i dex (stringhe UTF-8/UTF-16)
hits = {}
for dexname in sorted(glob.glob(os.path.join(BASE, "apk", "*.dex"))):
    data = open(dexname, "rb").read()
    for pat in [b"RedFly", b"redfly", b"und3fined", b"REDFLY"]:
        hits.setdefault(pat.decode(), []).append((os.path.basename(dexname), data.count(pat)))
print("dex string hits:", hits)
# strings libredfly_mods.so
print("=== libredfly_mods.so strings (head) ===")
print(run(["strings", "-n", "6", os.path.join(BASE, "apk", "lib", "arm64-v8a", "libredfly_mods.so")])[:4000])
print("=== DJI Fly main binary: RedFly/und3fined ===")
mb = open(os.path.join(app, "DJI Fly"), "rb").read()
print({p: mb.count(p.encode()) for p in ["RedFly", "redfly", "und3fined", "REDFLY"]})
# assets / res top
print("assets top:", sorted(os.listdir(os.path.join(BASE, "apk", "assets")))[:60])
print("res subdirs:", sorted(os.listdir(os.path.join(BASE, "apk", "res")))[:40])
