# RedFly → iOS — Fase 2: Reverse (solo reverse, nessun codice app)

**Data:** 2026-12-20 · **Stato:** ⏸️ **FERMO — in attesa di approvazione** · Nessun codice di app scritto.
Decisioni fissate: scope solo mod RedFly, base IPA DJI Fly iOS decriptato, target iPhone 16 Pro (A18),
firma Apple ID personale/sideload, repo `Nunu00/uav-ios-tools`. Piloti: 1) `WallpaperPack`, 2) `AircraftLed`.
Correzioni Fase 1 applicate: **48 feature** in `build.json` (verificato), **155 simboli JNI distinti / 43 prefissi**
(verificato). Hash originali invariati: APK `96F57B71…C02BB`, IPA `2B4F9781…2DCD`.

Confidenza: **CONFERMATO** (misurato) / **PROBABILE** / **NON DETERMINATO**.

---

## 1. Decompilazione `classes23.dex` (jadx 1.5.1)

- **CONFERMATO** — `fase2/jadx/classes23-src/`: 97 file Java, 89 classi top-level `redfly/mods/*` (elenco in Fase 1).
- **CONFERMATO** — `patch-log.json`: 171 patch (`patch0001`–`patch0171`), tutte **solo telemetria** (`PatchEvents.patchNNNN()` → `ModLog.patch()`): la patch vera è il DEX modificato, non classes23.
- **CONFERMATO** — `mod-menu.json`: schema `redfly.rc2-menu/v1`, albero pagine/children con `key` localizzate, `source` = percorso sorgente Android (`patchset/<feature>/android/redfly/mods/*.java`). Più `strings`, `build`, `baseline`, `apkSha256`, `retiredAboutRows`.
- **CONFERMATO** — `menu-files-ui.json`: JSON (non binario; il byte 0x8f era in un commento/UTF-8 con `errors='replace'`).
- **NON DETERMINATO** — comportamento esatto delle 48 feature: per ciascuna serve leggere la sua classe Java + le sue patch in `patch-log.json` (fatto solo per i due piloti).

## 2. Piloto 1 — `WallpaperPack` (= `AppearancePacks.java`)

- **CONFERMATO** — Non c'è classe `WallpaperPack`: è `AppearancePacks` + JNI `nAsset(path, stock)`, `nProductAsset(stock)`, `nText(lang, idx)` in `libredfly_mods.so` (5 stringhe: `RedFly: five themed backgrounds with daily rotation` / `Original: built-in DJI Fly backgrounds`).
- **CONFERMATO** — Comportamento: toggle `stock_wallpapers` (default `true` = stock) in `SharedPreferences "redfly_appearance"`; se `stock=false`, sostituisce i Drawable di sfondo con `assets/redfly/wallpapers/redfly/main_page_background{0..3,default}.webp` (5 file, 69–503 KB) decodificati in background e applicati a tutti i `Background` registrati (WeakReference). `nAsset` decide il percorso asset; se vuoto → originale DJI.
- **CONFERMATO** — Hook Android: `patch0017–0020` in `DJIMainPageFragment` (`getDefaultBackgroundDrawable`, `getTodayBackgroundDrawable`, `onCreateView`, `updateBackgroundLiveInfo`).
- **CONFERMATO** — Menu: `AppearancePacks.addSettings(ModMenu, LayoutInflater)` → `menuPage("wallpaper_pack.wallpaper_group")` + `modMenu.link(root, text(0))`; `populateMenu` aggiunge anche righe opzionali `WaypointLite/WindHud/BatteryHud/CleanFpv/PhoneQuickToggles`. Testi da `nText(LicenseTab.languageTag(), idx)` (localizzazioni dentro `libredfly_mods.so`, non in risorse Android).
- **iOS (PROBABILE)** — Hook: `DJI_Fly` Swift: classi con `backgroundImageView`/`_horizontalBackgroundImageView`/`_verticalBackgroundImageView` (stringhe `_TtC7DJI_Fly…`, `$__lazy_storage_$_backgroundImageView`). Nessun simbolo `DJIMainPageFragment` (Java) — nome Swift del ViewController NON DETERMINATO (serve disassemblare `DJI Fly` con `nm`/Hopper: non disponibile su Windows, in Fase 3 con `macos-26`).
- **NON DETERMINATO** — rotazione giornaliera: `nAsset` in C++ sceglie `main_page_background{0..3}` per giorno? PROBABILE (5 file = 4 rotanti + default), da confermare disassemblando `libredfly_mods.so` (Ghidra).

## 3. Piloto 2 — `AircraftLed` (LED bracci)

- **CONFERMATO** — Chiave SDK: `UAVFlightControllerKey / LEDsSettings` (oggetto con getter/setter `FrontLEDsOn`, `RearLEDsOn`, `StatusIndicatorOn`, `NavigationEnabled`). Toggle = entrambi Front+Rear = desiderato; gli altri due campi preservati.
- **CONFERMATO** — Due strade:
  1. **Hash (principale)**: `probe()` → `nHashes()` → `nPacket(certificate, hash, -1)` (lettura) / `nPacket(cert, hash, 0|1)` (scrittura); `nDecode(hash, risposta)`; confronto con `nTarget(z)`. Richiede `ParameterEditor.nTrusted(certificate)` = SHA-256 della firma APK (su iOS: SHA-256 della firma del binario — NON DETERMINATO quale firma iOS usi il C++: Apple `Apple iPhone OS Application Signing`?).
  2. **SDK (fallback `hash==0`)**: `UAVKeyManager.x(UAVKey.i(info("UAVFlightControllerKey","LEDsSettings")), nuovoOggetto, ISetCallback)` con timeout 1200 ms, poi readback.
- **CONFERMATO** — Trasporto hash: `ParameterTransport.hashRequest(packet, write)` → `exchange([2,3,0,2,0,3, 248|249, 650, 1], 0, packet, …)` → `Wire extends uav.midware.data.manager.P3.DataBase`, `doPack()` imposta `_sendData=payload`, `SendPack{f,g,h,j,k,l,m,n,u,v} = route[0..8]`, `start(SendPack, UAVDataCallBack)` → `getRecData()`. Timeout: 1800/3000 ms.
- **CONFERMATO** — Connessione: osserva `UAVKeyManager.w(..., "Connection")` e `UAVProductKey/SerialNumber`; sessione valida solo se serial corrente; retry readback 2× con sleep 150 ms.
- **CONFERMATO** — Hook Android: `patch0054–0056` in `FlightOSDTopGpsExpandShell.<init>` → `AircraftLed.attach(View)` aggiunge switch via `AircraftGps.switchHost/addControl` + chip QuickPanel `"LED"`. RC button: `prepareRcButton/runRcButton`.
- **iOS (CONFERMATO simboli / PROBABILE hook)**: C++ `uav::sdk::GetValueSharedPtr<LEDsSettings>`, `GetConfigValueHandler<LEDsSettings>`, `SetConfigValueHandler<LEDsSettings>`; ObjC `UAVKey`, `UAVKeyInfo<UAVKeyGettableProtocol>`, `BaseKeyManager` (Swift `s14BaseKeyManager0…`), `FlyLedSettingModel` (`@"<FlyLedSettingModel>"`), `LEDsSettings` con `_frontLEDsOn/_rearLEDsOn`. Punto di attach esatto (classe Swift FPV top shell) NON DETERMINATO.
- **NON DETERMINATO** — `nHashes/nPacket/nDecode/nTarget` sono in C++ `libredfly_mods.so` (crittografia/hash proprietario): serve Ghidra per portarli in C++ iOS, o riuso del `.so` via `libffi`? PROBABILE: riscrittura C++ (i simboli `redfly_mods::wallpaper_pack::asset` confermano C++ con mangling Rust-like `_RNv…`).

## 4. Entitlements, firma, architettura

- **CONFERMATO** (parsing `LC_CODE_SIGNATURE` superblob, tipo 0x5): entitlements del binario principale:
  `application-identifier = XMUP6559UU.com.dji.golite`, `com.apple.developer.team-identifier = XMUP6559UU`,
  `aps-environment = production`, `applesignin: Default`, `networking.HotspotConfiguration: true`, `networking.wifi-info: true`,
  `wifi-aware: [Subscribe]`, `com.apple.external-accessory.wireless-configuration: true`. **Nessun** `keychain-access-groups`, `associated-domains`, `app-groups`.
- **CONFERMATO** — CMS (blob 0x10000, `fade0b01`): firmatario `CN=Apple iPhone OS Application Signing, OU=iPhone, O=Apple Inc.` (catena Apple Root CA → Apple iPhone Certification Authority). **Nessuna foglia sviluppatore** → IPA da App Store (ri-firmato da Apple), non da build DJI. Team DJI = `XMUP6559UU`.
- **CONFERMATO** — Framework (UAVAPPBusiness, UAVAppService, LogicSystem, UAVPlayback): superblob senza entitlements (solo CodeDirectory 0x2 + 0x1000/0x10000).
- **CONFERMATO** — Tutti i binari: `LC_ENCRYPTION_INFO_64 cryptid=0`, `cputype 0x0100000c, cpusubtype 0` = **arm64, non arm64e**.
- **NON DETERMINATO** — arm64 non-arm64e su iPhone 16 Pro (A18): Apple richiede arm64e per iPhone 15+? PROBABILE: A18 esegue arm64 (non-arm64e) se `UIRequiredDeviceCapabilities: [arm64]` e senza `get-task-allow`; **da testare solo su device fisico** (Fase 5). Rischio: iOS 18+ può bloccare binari non-arm64e su A18.

## 5. Punti di hook iOS (sintesi)

| Funzione Android | iOS (evidenza) | Confidenza |
|---|---|---|
| Entry `UAVApplication.onCreate` / `DJIApplication` | `UIApplicationMain` + `SceneDelegate` Swift (`_TtC…SceneDelegate`, `GoogleUtilities/SceneDelegateSwizzler`) | CONFERMATO (simboli) / PROBABILE (punto unico) |
| `DJIMainPageFragment` (sfondo) | ViewController Swift con `backgroundImageView`/`_horizontalBackgroundImageView` | PROBABILE |
| `FlightOSDTopGpsExpandShell` (LED) | `FFI…FlightOSDTop*ShellModel` Swift (`_TtC6UAVKMP…`) + `FlyLedSettingModel` | PROBABILE |
| Menu impostazioni (`MviSettingFragment`/`BaseSettingShell`) | NON DETERMINATO (stringhe `SettingItemContainer`/`MediaSettingDBItem` in UAVPlayback) | NON DETERMINATO |
| `UAVKeyManager`/`UAVKey` | `UAVKey`/`UAVKeyInfo` ObjC + `BaseKeyManager` Swift | CONFERMATO (simboli) |
| `DataBase`/`SendPack` (P3) | `uav::sdk` C++ `Get/SetConfigValueHandler<LEDsSettings>` | CONFERMATO (simboli) |

## 6. Design piloti end-to-end (Fase 3, dopo approvazione)

1. **WallpaperPack**: dylib `RedFlyMods.framework` (ObjC/Swift) con `+load`; hook su `backgroundImageView` (swizzle `setImage:`/assegnazione) → se toggle `NSUserDefaults "redfly_appearance.stock_wallpapers"` false, carica `main_page_background{0..3,default}.webp` da bundle (copia `assets/redfly/wallpapers/`). Menu: riga in impostazioni DJI via hook ViewController impostazioni (da individuare). Test: lancio, menu, toggle, ritorno home → sfondo cambia. Nessun drone.
2. **AircraftLed**: stesso dylib; porta C++ `nHashes/nPacket/nDecode/nTarget` (da Ghidra); scrittura via `SetConfigValueHandler<LEDsSettings>` (C++) o `UAVKeyManager` ObjC; UI: chip LED in top shell FPV. Test: drone a terra, toggle → LED bracci on/off, readback confermato.
3. **Build**: GitHub Actions `macos-26`: `unzip IPA → inserisci LC_LOAD_DYLIB → codesign inside-out (framework → appex → app) con entitlements §4 + team personale → zip`. Firma Apple ID personale, scadenza 7 giorni (sideload AltStore/Sideloadly).
4. **Verifica**: `codesign -dvv` + `otool -l` + hash; lancio su iPhone 16 Pro fisico.

## 7. NON DETERMINATO (chiudere in Fase 3)

1. Nome Swift esatto del ViewController home e delle impostazioni. 2. C++ di `nAsset/nHashes/nPacket/nDecode/nTarget` (Ghidra su `libredfly_mods.so`). 3. Quale firma valida `nTrusted` su iOS. 4. arm64 non-arm64e su A18. 5. Se il dylib deve essere firmato con `get-task-allow` per debug. 6. Comportamento delle altre 46 feature (leggere classi Java + patch).

---

### Evidenze

`fase2/jadx/classes23-src/` (97 Java), `fase2/jadx/jadx-classes23.log`, `fase2/entitlements/parse_codesig.py`, `fase2/entitlements/codesig.txt`, `fase2/entitlements/DJI Fly-cms.der`, `inventario/` (Fase 1), `assets/redfly/{patch-log.json,mod-menu.json,menu-files-ui.json,build.json}`.
