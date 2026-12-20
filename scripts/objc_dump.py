import struct, sys
p = r'C:\Antigravity\REDFLY\progetto\_estrazione\ipa\Payload\DJI Fly.app\DJI Fly'
d = open(p, 'rb').read()
ncmds = struct.unpack_from('<I', d, 16)[0]
off = 32; segs = []; secs = {}
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, off)
    if cmd == 0x19:
        name = d[off+8:off+24].split(b'\x00')[0].decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', d, off+24)
        segs.append((vmaddr, fileoff, filesize))
        nsects = struct.unpack_from('<I', d, off+64)[0]
        so = off + 72
        for _j in range(nsects):
            sn = d[so:so+16].split(b'\x00')[0].decode()
            secs[sn] = (struct.unpack_from('<Q', d, so+32)[0], struct.unpack_from('<Q', d, so+40)[0], struct.unpack_from('<I', d, so+48)[0])
            so += 80
    off += size

def va2off(va):
    for vm, fo, fsz in segs:
        if vm <= va < vm + fsz: return va - vm + fo
    raise KeyError(hex(va))
def q_va(va): return struct.unpack_from('<Q', d, va2off(va))[0]          # Q puntato da va
def q_off(o): return struct.unpack_from('<Q', d, o)[0]                    # Q a fileoff o
def cstr_va(va): o = va2off(va); return d[o:d.index(b'\x00', o)].decode(errors='replace')
def class_name(cls_va):
    data_va = q_off(va2off(cls_va) + 32)
    return cstr_va(q_off(va2off(data_va) + 24))

def ro_of(cls_va):
    return va2off(q_off(va2off(cls_va) + 32) & ~1)  # fileoff di class_ro_t

def dump_methods(ml_va, label):
    if not ml_va: print(f' {label}: (none)'); return
    o = va2off(ml_va); entsize, count = struct.unpack_from('<II', d, o)
    print(f' {label}:')
    for i in range(count):
        e = o + 8 + i * entsize
        name_va, types_va, imp = struct.unpack_from('<QQQ', d, e)
        print(f'   {cstr_va(name_va)}  {cstr_va(types_va)}  imp={hex(imp)}')

def dump_ivars(iv_va, label):
    if not iv_va: print(f' {label}: (none)'); return
    o = va2off(iv_va); entsize, count = struct.unpack_from('<II', d, o)
    print(f' {label}:', [(cstr_va(struct.unpack_from('<Q', d, o+8+i*entsize+8)[0]), cstr_va(struct.unpack_from('<Q', d, o+8+i*entsize+16)[0])) for i in range(count)])

def dump_props(pl_va, label):
    if not pl_va: print(f' {label}: (none)'); return
    o = va2off(pl_va); entsize, count = struct.unpack_from('<II', d, o)
    print(f' {label}:', [(cstr_va(q_off(o+8+i*entsize)), cstr_va(q_off(o+8+i*entsize+8))) for i in range(count)])

targets = set(sys.argv[1:]) or {'UAVLEDsSettings', 'UAVKey', 'UAVKeyManager'}
addr, sz, fo = secs['__objc_classlist']
for i in range(sz // 8):
    cls_va = struct.unpack_from('<Q', d, fo + i*8)[0]
    try: name = class_name(cls_va)
    except Exception: continue
    if name not in targets: continue
    ro = ro_of(cls_va)
    sup_va = q_off(va2off(cls_va) + 8)
    try: sup = class_name(sup_va)
    except Exception: sup = hex(sup_va)
    print(f'=== {name}  superclass={sup}')
    dump_methods(q_off(ro + 32), 'instance methods')
    dump_ivars(q_off(ro + 48), 'ivars')
    dump_props(q_off(ro + 56), 'properties')
    isa = q_off(va2off(cls_va))
    mro = ro_of(isa)
    dump_methods(q_off(mro + 32), 'class methods')
    dump_ivars(q_off(mro + 48), 'class ivars')
    dump_props(q_off(mro + 56), 'class properties')
