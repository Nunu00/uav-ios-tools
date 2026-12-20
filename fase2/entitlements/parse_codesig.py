# -*- coding: utf-8 -*-
import struct, plistlib, subprocess, os
APP = r"C:\Antigravity\REDFLY\progetto\_estrazione\ipa\Payload\DJI Fly.app"
def cmds(path):
    d=open(path,'rb').read(65536)
    magic,ncmds=struct.unpack_from('<II', d, 0)
    off=32
    out={}
    for _ in range(ncmds):
        cmd,cmdsize=struct.unpack_from('<II', d, off)
        out.setdefault(cmd,[]).append((off,cmdsize))
        off+=cmdsize
    return out
def parse(path):
    d=open(path,'rb').read()
    cs=cmds(path).get(0x1d)
    print("==", path)
    if not cs: print(" no LC_CODE_SIGNATURE"); return
    off,sz=cs[0]
    dataoff,datasize=struct.unpack_from('<II', d, off+8)
    print(f" signature dataoff={dataoff} datasize={datasize}")
    magic,length=struct.unpack_from('>II', d, dataoff)
    print(f" superblob magic=0x{magic:08x} len={length} count={struct.unpack_from('>I',d,dataoff+8)[0]}")
    # index: type, offset pairs
    idx={}
    for i in range(struct.unpack_from('>I',d,dataoff+8)[0]):
        t,o=struct.unpack_from('>II', d, dataoff+12+i*8); idx[t]=o
    print(" blob types:", {hex(k):v for k,v in idx.items()})
    # 0x0002 codeDirectory, 0x0005 entitlements, 0x0006 entitlements2 (DER), 0x0007 req, 0x0004 CMS
    for t,name in [(5,'entitlements'),(6,'entitlements-der'),(2,'codedirectory'),(4,'CMS')]:
        if t not in idx: continue
        bo=dataoff+idx[t]
        bm,bl=struct.unpack_from('>II', d, bo)
        print(f"  {name} magic=0x{bm:08x} len={bl} first_bytes={d[bo:bo+24].hex()}")
        if t in (5,6):
            # plist blob: first 4 bytes? entitlements blob: magic(4) len(4) then plist
            try:
                pl=plistlib.loads(d[bo+8:bo+bl])
                print(f"  {name} PLIST:"); print(plistlib.dumps(pl, indent=4).decode()[:4000])
                open(r"C:\Antigravity\REDFLY\progetto\fase2\entitlements\%s-%s.plist"%(name, os.path.basename(path).replace(' ','_')),'wb').write(d[bo+8:bo+bl])
            except Exception as e: print("  plist parse:", e)
        if t==4:
            # CMS: dump first bytes, try openssl cms -inform DER
            open(r"C:\Antigravity\REDFLY\progetto\fase2\entitlements\%s-cms.der"%os.path.basename(path).replace(' ','_'),'wb').write(d[bo:bo+bl])
    # LC_ENCRYPTION_INFO_64
    for off,sz in cmds(path).get(0x2c,[]):
        print(" encryption:", struct.unpack_from('<IIII', d, off+8))
    # LC_BUILD_VERSION
    for off,sz in cmds(path).get(0x32,[]):
        print(" build_version:", struct.unpack_from('<IIII', d, off+8))
parse(os.path.join(APP,"DJI Fly"))
for f in ["Frameworks/UAVAPPBusiness.framework/UAVAPPBusiness","Frameworks/UAVAppService.framework/UAVAppService","Frameworks/LogicSystem.framework/LogicSystem","Frameworks/UAVPlayback.framework/UAVPlayback"]:
    p=os.path.join(APP,f)
    if os.path.exists(p): parse(p)
