# RedFly → iOS — Fase 3: piloti (codice)

**Data:** 2026-12-20 · **Repo:** `Nunu00/uav-ios-tools` · **Target:** iPhone 16 Pro (A18), firma Apple ID personale/sideload.

## Verifiche (CONFERMATO)
- `build.json`: 48 feature; `nm -D libredfly_mods.so`: 155 simboli definiti.
- Disassemblaggio `libredfly_mods.so` (capstone): `nAsset` (0xc4ad4) — se basename ∈
  `{main_page_background{0..3,default}.webp}` restituisce prefisso `expansion/internal/main_img/` (stock)
  o `redfly/wallpapers/redfly/` (RedFly); nessuna chiamata data → la rotazione giornaliera la fa DJI.
  `nTarget` (0xbc160): on=0xEF, off=0x00. `nPacket` (0xbbe84): cert SHA-256 hex atteso
  `e49117adde28ef0252ddf7e3b35d4a399c7dc9001cbf0748d526e36ea3717e18` (64 char), hash ∈
  `{0xf315914e, 0xedce59a2}`, pacchetto `[hash LE][0xEF|0x00]` (5 B) / `[hash LE]` (4 B, lettura).
- `tools/patch_ipa.py`: testato su copia del binario principale — `add_load_dylib` (sostituisce LC_UUID,
  nessun fileoff spostato) + `macho_info` (arm64 non-arm64e, cryptid=0) passano.

## Codice
- `RedFlyMods/RedFlyMods.{h,m}`: `+load` + swizzle `UIImageView.setImage:`; `RFMods` (prefisso asset,
  decode WebP, `NSUserDefaults redfly_appearance.stock_wallpapers`); `RFLed` (`nTarget/nPacket` portati,
  `writeLEDs:` SDK path via runtime `UAVKey/UAVKeyManager`).
- `tools/patch_ipa.py`: verifica hash IPA, estrae, inserisce `Frameworks/RedFlyMods.framework` + LC_LOAD_DYLIB.
- `tools/sign.sh`: entitlements Fase 2 + `get-task-allow`, firma inside-out.
- `.github/workflows/build.yml`: `macos-26`, clang arm64, patch, firma, artifact.

## NON DETERMINATO (da test su iPhone 16 Pro)
1. Nome Swift del ViewController home / impostazioni (hook menu e sfondo esatti).
2. Classe ObjC che espone i campi `LEDsSettings` (riflessione `info()` come Android).
3. arm64 non-arm64e su A18 / iOS 18+: lancio reale.
4. Hash path LED: con firma personale il cert ≠ DJI → solo SDK path funziona (PROBABILE).

## Test (da fare su device)
1. `gh workflow run build.yml` → artifact `redfly-ios-signed.ipa` → AltStore/Sideloadly.
2. WallpaperPack: lancio, home, toggle stock→RedFly → sfondo cambia, nessun drone.
3. AircraftLed: drone a terra, chip LED → LED bracci on/off, readback.
