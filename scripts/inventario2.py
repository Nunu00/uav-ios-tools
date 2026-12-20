# -*- coding: utf-8 -*-
import os, json, plistlib, struct, subprocess, zipfile, re, logging
logging.disable(logging.CRITICAL)
from androguard.core.axml import AXMLPrinter
from androguard.core.apk import APK
try:
    from loguru import logger as _lg; _lg.remove()
except Exception: pass
BASE = r"C:\Antigravity\REDFLY\progetto\_estrazione"
INV = r"C:\Antigravity\REDFLY\progetto\inventario"
def w(name, txt):
    with open(os.path.join(INV, name), "w", encoding="utf-8") as f: f.write(txt)
    print(">>", name)

# ---- AndroidManifest via androguard ----
apk = APK(r"C:\Antigravity\REDFLY\redfly.apk")
man = {"package": apk.get_package(), "app_name": apk.get_app_name(),
       "version_name": apk.get_androidversion_name(), "version_code": apk.get_androidversion_code(),
       "min_sdk": apk.get_min_sdk_version(), "target_sdk": apk.get_target_sdk_version(),
       "max_sdk": apk.get_max_sdk_version(), "main_activity": apk.get_main_activity(),
       "native_libs": apk.get_libraries(), "dex_count": len(list(apk.get_dex_names())),
       "permissions": sorted(apk.get_permissions()), "activities": sorted(apk.get_activities()),
       "services": sorted(apk.get_services()), "receivers": sorted(apk.get_receivers()),
       "providers": sorted(apk.get_providers().keys()) if isinstance(apk.get_providers(), dict) else sorted(apk.get_providers()), "meta_data": {},
       "is_signed": apk.is_signed(), "is_signed_v1": apk.is_signed_v1(), "is_signed_v2": apk.is_signed_v2(),
       "is_signed_v3": apk.is_signed_v3(), "is_signed_v31": apk.is_signed_v31(), "signature_names": apk.get_signature_names(), "certificates": []}
for c in apk.get_certificates():
    try: man["certificates"].append({"subject": str(c.subject), "issuer": str(c.issuer),
        "serial": str(c.serial_number), "version": c.version, "sig_alg": c.signature_alg,
        "valid_from": str(c.valid_from), "valid_to": str(c.valid_to),
        "sha256": c.sha256 if hasattr(c, "sha256") else None, "md5": c.md5 if hasattr(c, "md5") else None})
    except Exception as e: man["certificates"].append({"err": str(e)})
w("01_apk-manifest.json", json.dumps(man, indent=1, ensure_ascii=False, default=str))
axml = AXMLPrinter(open(os.path.join(BASE, "apk", "AndroidManifest.xml"), "rb").read()).get_buff().decode("utf-8", "replace")
w("01b_apk-AndroidManifest.xml", axml)

# raw manifest meta-data / uses-feature / application attrs
txt = axml
print("uses-feature:", re.findall(r'<uses-feature[^>]*>', txt)[:20])
print("application tag:", re.search(r'<application[^>]*>', txt, re.S).group(0)[:1500] if re.search(r'<application[^>]*>', txt, re.S) else None)

# ---- IPA Info.plist ----
app = os.path.join(BASE, "ipa", "Payload", "DJI Fly.app")
with open(os.path.join(app, "Info.plist"), "rb") as f: info = plistlib.load(f)
w("02_ipa-Info.plist.json", json.dumps(info, indent=1, ensure_ascii=False, default=str))
print("IPA Info.plist keys:", sorted(info.keys()))
for k in ["CFBundleIdentifier","CFBundleDisplayName","CFBundleName","CFBundleShortVersionString",
          "CFBundleVersion","MinimumOSVersion","DTPlatformVersion","DTSDKName","DTXcode","DTXcodeBuild",
          "CFBundleSupportedPlatforms","UIDeviceFamily","CFBundleExecutable","LSRequiresIPhoneOS",
          "DTPlatformName","BuildMachineOSBuild","CFBundleInfoDictionaryVersion"]:
    print(f"  {k} = {info.get(k)}")
print("  URLTypes:", info.get("CFBundleURLTypes"))
print("  LSApplicationQueriesSchemes:", info.get("LSApplicationQueriesSchemes"))
print("  RequiredBackgroundModes:", info.get("RequiredBackgroundModes"))
print("  NSAppTransportSecurity:", info.get("NSAppTransportSecurity"))
print("  Privacy usages:", {k: v for k, v in info.items() if k.startswith("NS") and "UsageDescription" in k})

# ---- Mach-O parser: fat, LC_ENCRYPTION_INFO, LC_BUILD_VERSION, LC_CODE_SIGNATURE ----
def macho(path):
    data = open(path, "rb").read(1 << 20)
    magic = data[:4]
    out = {"file": path, "size": os.path.getsize(path), "magic": magic.hex()}
    def parse_one(off, is64, cputype):
        # header: magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags [, reserved]
        hdr = struct.unpack_from("<IIIIIII" + ("I" if is64 else ""), data, off)
        ncmds = hdr[4]; p = off + (32 if is64 else 28)
        cmds = {}
        for _ in range(ncmds):
            if p + 8 > len(data): break
            cmd, size = struct.unpack_from("<II", data, p)
            if cmd == 0x21:  # LC_ENCRYPTION_INFO
                cryptoff, cryptsize, cryptid = struct.unpack_from("<III", data, p + 8)
                cmds["LC_ENCRYPTION_INFO"] = {"cryptoff": cryptoff, "cryptsize": cryptsize, "cryptid": cryptid}
            elif cmd == 0x2A:  # LC_ENCRYPTION_INFO_64
                cryptoff, cryptsize, cryptid, pad = struct.unpack_from("<IIII", data, p + 8)
                cmds["LC_ENCRYPTION_INFO_64"] = {"cryptoff": cryptoff, "cryptsize": cryptsize, "cryptid": cryptid}
            elif cmd == 0x32:  # LC_BUILD_VERSION
                platform, minos, sdk, ntools = struct.unpack_from("<IIII", data, p + 8)
                cmds["LC_BUILD_VERSION"] = {"platform": platform, "minos_raw": minos, "sdk_raw": sdk, "ntools": ntools,
                    "minos": f"{minos>>16}.{minos&0xffff}", "sdk": f"{sdk>>16}.{sdk&0xffff}"}
            elif cmd == 0x1D:  # LC_CODE_SIGNATURE
                cmds["LC_CODE_SIGNATURE"] = {"dataoff": struct.unpack_from("<I", data, p + 8)[0], "datasize": struct.unpack_from("<I", data, p + 12)[0]}
            elif cmd == 0x24: cmds["LC_UUID"] = data[p+8:p+24].hex()
            p += size
        return {"offset": off, "is64": is64, "cputype": cputype, "ncmds": ncmds, "cmds": cmds}
    if magic in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):  # fat BE
        nfat = struct.unpack_from(">I", data, 4)[0]
        slices = []
        for i in range(nfat):
            cputype, cpusub, off, size, align = struct.unpack_from(">IIIII", data, 8 + i * 20)
            slices.append(parse_one(off, cputype in (0x01000007, 0x0100000C), cputype))
        out["fat_archs"] = slices
    else:
        out["single"] = parse_one(0, magic in (b"\xcf\xfa\xed\xfe",), struct.unpack_from("<I", data, 4)[0])
    return out

targets = [os.path.join(app, "DJI Fly")]
for fw in sorted(os.listdir(os.path.join(app, "Frameworks"))):
    fwpath = os.path.join(app, "Frameworks", fw)
    # binary = Frameworks/<name>.framework/<name> (name senza .framework)
    inner = os.path.join(fwpath, fw[:-10]) if fw.endswith(".framework") else None
    if inner and os.path.isfile(inner): targets.append(inner)
    elif os.path.isfile(fwpath): targets.append(fwpath)
res = [macho(t) for t in targets if os.path.isfile(t)]
w("03_ipa-macho.json", json.dumps(res, indent=1, ensure_ascii=False, default=str))
for r in res:
    archs = r.get("fat_archs") or [r.get("single")]
    print(r["file"].replace(BASE, ""), "size", r["size"], [(a.get("cputype"), a.get("cmds", {}).get("LC_ENCRYPTION_INFO") or a.get("cmds", {}).get("LC_ENCRYPTION_INFO_64"), a.get("cmds", {}).get("LC_BUILD_VERSION")) for a in archs])

# ---- embedded.mobileprovision / entitlements ----
print("mobileprovision in app:", os.path.isfile(os.path.join(app, "embedded.mobileprovision")))
print("PkgInfo:", open(os.path.join(app, "PkgInfo"), "rb").read())
print("PrivacyInfo.xcprivacy exists:", os.path.isfile(os.path.join(app, "PrivacyInfo.xcprivacy")))
if os.path.isfile(os.path.join(app, "PrivacyInfo.xcprivacy")):
    with open(os.path.join(app, "PrivacyInfo.xcprivacy"), "rb") as f: w("04_ipa-PrivacyInfo.json", json.dumps(plistlib.load(f), indent=1, default=str, ensure_ascii=False))
# CodeResources
cr = os.path.join(app, "_CodeSignature", "CodeResources")
print("CodeResources size:", os.path.getsize(cr))
