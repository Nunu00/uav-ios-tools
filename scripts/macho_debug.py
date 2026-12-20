import struct
for path in [r"C:\Antigravity\REDFLY\progetto\_estrazione\ipa\Payload\DJI Fly.app\DJI Fly",
             r"C:\Antigravity\REDFLY\progetto\_estrazione\ipa\Payload\DJI Fly.app\Frameworks\AFNetworking.framework\AFNetworking"]:
    d = open(path, "rb").read(1 << 20)
    ncmds = struct.unpack_from("<I", d, 16)[0]
    print(path, "ncmds", ncmds)
    p = 32
    for i in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, p)
        if cmd in (0x21, 0x2A, 0x32, 0x1D, 0x24, 0x2C, 0x2B, 0x29):
            print(f"  #{i} cmd=0x{cmd:x} size={size} raw={d[p:p+size].hex()}")
            if cmd in (0x21, 0x2A):
                print("     fields after cmd/size:", struct.unpack_from("<IIII", d, p + 8))
            if cmd == 0x32:
                print("     BUILD_VERSION fields:", struct.unpack_from("<IIII", d, p + 8))
        p += size
    print("  end p", p, "expected", 32 + struct.unpack_from("<I", d, 20)[0])
