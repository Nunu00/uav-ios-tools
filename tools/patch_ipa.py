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
    ncmds, sizeofcmds = struct.unpack_from("<II", d, 16)
    # Append in coda ai load commands (padding prima della prima sezione):
    # gli ordinali dylib esistenti NON si spostano (sostituire LC_UUID li
    # shiftava di 1 -> ogni simbolo esterno legava al dylib precedente).
    cmdsize = (24 + len(dylib_name.encode()) + 1 + 7) & ~7
    pos = 32 + sizeofcmds
    # Prima sezione di __TEXT: limite massimo per il nuovo comando.
    first_section_off = None
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0x19 and d[off + 8:off + 24].split(b"\x00")[0] == b"__TEXT":
            nsects = struct.unpack_from("<I", d, off + 64)[0]
            first_section_off = struct.unpack_from("<I", d, off + 72 + 48)[0]  # section_64.offset
            break
        off += size
    assert first_section_off is not None and pos + cmdsize <= first_section_off, "nessun padding per LC_LOAD_DYLIB"
    struct.pack_into("<IIIIII", d, pos, 0x0c, cmdsize, 24, 0, 0, 0)
    d[pos + 24:pos + 24 + len(dylib_name)] = dylib_name.encode()
    for i in range(pos + 24 + len(dylib_name), pos + cmdsize):
        d[i] = 0
    struct.pack_into("<I", d, 16, ncmds + 1)
    struct.pack_into("<I", d, 20, sizeofcmds + cmdsize)
    open(path, "wb").write(d)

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
