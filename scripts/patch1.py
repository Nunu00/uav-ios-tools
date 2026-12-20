p = r"C:\Antigravity\REDFLY\progetto\scripts\inventario2.py"
t = open(p, encoding="utf-8").read()
t = t.replace('"is_signed_v3": apk.is_signed_v3(), "certificates"',
              '"is_signed_v3": apk.is_signed_v3(), "is_signed_v31": apk.is_signed_v31(), "signature_names": apk.get_signature_names(), "certificates"')
open(p, "w", encoding="utf-8").write(t)
print("patched" if "is_signed_v31" in t else "FAIL")
