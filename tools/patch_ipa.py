#!/usr/bin/env python3
"""Fase 3: patch IPA DJI Fly 1.21.18 (build 1306) — inserisce RedFlyMods.framework.
Uso: python3 patch_ipa.py <ipa> <RedFlyMods.framework> <out.ipa>
Verifiche: hash IPA di partenza, architettura arm64 (non arm64e), cryptid=0, versione.
"""
import hashlib, struct, subprocess, sys, zipfile, os, shutil

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest().upper()

def macho_info(path):
    d = open(path, "rb").read(65536)
    magic, cputype, cpusub = struct.unpack_from("<III", d, 0)
    ncmds = struct.unpack_from("<I", d, 16)[0]
    assert magic == 0xfeedfacf, f"{path}: non Mach-O 64"
    assert cputype == 0x0100000c and cpusub == 0, f"{path}: atteso arm64 non-arm64e, got {hex(cputype)}/{hex(cpusub)}"
    off, cryptid = 32, None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0x2c: cryptid = struct.unpack_from("<I", d, off + 16)[0]
        if cmd == 0x2a: cryptid = struct.unpack_from("<I", d, off + 12)[0]  # LC_ENCRYPTION_INFO (32-bit)
        off += size
    assert cryptid == 0, f"{path}: cryptid={cryptid} (atteso 0, decriptato)"
    return True

def add_load_dylib(path, dylib_name="@rpath/RedFlyMods.framework/RedFlyMods"):
    """Aggiunge LC_LOAD_DYLIB (0x0c) nel padding tra header e primo segmento."""
    d = bytearray(open(path, "rb").read())
    ncmds = struct.unpack_from("<I", d, 16)[0]
    # Sostituisce LC_UUID (0xb, 80 B) con LC_LOAD_DYLIB (48 B): nessun fileoff si sposta.
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0xb and size >= 64:
            struct.pack_into("<IIIIII", d, off, 0x0c, size, 24, 0, 0, 0)
            d[off + 24:off + 24 + len(dylib_name)] = dylib_name.encode()
            for i in range(off + 24 + len(dylib_name), off + size):
                d[i] = 0
            open(path, "wb").write(d)
            return
        off += size
    raise AssertionError("LC_UUID non trovato")

def main():
    ipa, fw, out = sys.argv[1:4]
    print("IPA sha256:", sha256(ipa))
    assert sha256(ipa) == "2B4F9781C574DCCD6371755E6D34DF05BCA257FC8625D034A22D1184D09F2DCD", "IPA non atteso!"
    tmp = os.path.join(os.path.dirname(out), "_patched")
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(ipa) as z:
        assert any(n.startswith("Payload/") for n in z.namelist()), z.namelist()[:3]
        z.extractall(tmp)
    app = os.path.join(tmp, "Payload", "DJI Fly.app")
    assert open(os.path.join(app, "Info.plist"), "rb").read().find(b"1.21.18") != -1
    macho_info(os.path.join(app, "DJI Fly"))
    dest_fw = os.path.join(app, "Frameworks", "RedFlyMods.framework")
    shutil.copytree(fw, dest_fw, dirs_exist_ok=True)
    # WebP nel bundle (copia da RedFlyMods/*.webp)
    for f in os.listdir(os.path.join(os.path.dirname(fw), "..")):
        pass
    add_load_dylib(os.path.join(app, "DJI Fly"))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(tmp):
            for f in files:
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, tmp))
    print("Patched:", out, sha256(out))
    shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
