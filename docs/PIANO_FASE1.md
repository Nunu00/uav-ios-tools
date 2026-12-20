# RedFly → iOS — Fase 1: Inventario + Piano

**Data:** 2026-12-20 · **Stato:** ⏸️ **FERMO — in attesa di approvazione** · Nessun codice di app scritto.
Solo script di inventario in `progetto/scripts/` e output in `progetto/inventario/`.

> **Regola di lettura:** ogni affermazione porta la confidenza: **CONFERMATO** (misurato sui file),
> **PROBABILE** (evidenza forte, non diretta), **NON DETERMINATO** (da verificare in Fase 2).
> DJI Fly Android ≠ DJI Fly iOS: dove differiscono è detto esplicitamente.
> Cartella di partenza `C:\Antigravity\REDFLY\` **non modificata** (solo lettura). Tutto il lavoro è in `progetto/`.

---

## 1. Materiale di partenza (verificato)

| File | Dimensione | SHA-256 | SHA-1 | MD5 |
|---|---|---|---|---|
| `redfly.apk` | 744.209.429 B | `96F57B7143F134D0B839F3DE1687BDC58C660A565643570C6B618E97352C02BB` | `709BC36F4D43E130CA8877EED212FD020EEA6522` | `C7311FEDF38E40A3EF2A79374419B5E1` |
| `com.dji.golite_v1.21.18_und3fined.ipa` | 896.426.723 B | `2B4F9781C574DCCD6371755E6D34DF05BCA257FC8625D034A22D1184D09F2DCD` | `B81DC680BB724C91CEB4E5A7054A278148B12BE5` | `E7D95E4919693AF61FC055F49A4D0F9F` |

- **CONFERMATO** — hash ricalcolati con `Get-FileHash` il 2026-12-20; originali in sola lettura (`-a----`).
- **CONFERMATO** — GitHub: account `Nunu00` loggato, scope `repo`+`workflow` OK. Nessun repo RedFly creato ancora.

## 2. Inventario Android — `redfly.apk` (DJI Fly moddata)

| Voce | Valore | Confidenza |
|---|---|---|
| Package / label | `dji.go.v5` / label **"DJI Fly"** (non "RedFly") | CONFERMATO |
| Versione | `versionName 1.21.18`, `versionCode 3132440` (= `1.21.18.1003` in `assets/redfly/build.json`) | CONFERMATO |
| SDK | min 24 (Android 7), target/compile 34 (Android 14) | CONFERMATO |
| Architettura | **solo `arm64-v8a`** (209 `.so`, nessun `armeabi`/`x86`) | CONFERMATO |
| Entry / contenuti | 17.158 entry ZIP; 23 DEX (`dex\n037`/`039`, **in chiaro**); 183.544 classi; 13.881 file `res/` (nomi appiattiti/obfuscati, nessun `values-*` leggibile); 2.868 `assets/` | CONFERMATO |
| Entry point | `com.dji.component.application.DJIApplication`, launcher `DJIPureLaunchActivity` (265 Activity, 29 Service, 12 Receiver, 25 Provider, 58 permission) | CONFERMATO |
| Firma | v1+v2+v3 (non v3.1), `META-INF/DJIV6.RSA`, **CN="DJI Fly Mod v6", O="Mod", C=US**, RSA-2048/SHA-384, valida 2026-08-24 → 2054-01-09 → **firma da modder, non DJI** | CONFERMATO |
| **AppGuard** | **NO.** Zero occorrenze di `AppGuard`/`appguard` in: manifesto, 23 DEX, 209 `.so`, nomi file/assets. `guard` = solo `PropellerGuard` (palini), `vguardweb` (package query), `KeyguardManager`. DEX in chiaro, nessun packer (niente Jiagu/Bangcle/DexProtector). *Resta PROBABILE che una verifica di firma esista a runtime nel codice DJI (stringa assente), da confermare in Fase 2.* | CONFERMATO (stringhe) / PROBABILE (runtime) |

### Cosa è RedFly (strato mod, sopra DJI Fly 1.21.18)

- **CONFERMATO** — `classes23.dex` (619.404 B, 630 classi): quasi tutto `Lredfly/mods/*` — **89 classi top-level** (vedi §5).
- **CONFERMATO** — `lib/arm64-v8a/libredfly_mods.so`: **43 entry JNI** `Java_redfly_mods_<Feature>_n*` (vedi §5).
- **CONFERMATO** — `assets/redfly/`: `build.json` (mod_build 99, variant `phone`, channel `test`, repo update `lmdegreeds/redfly-phone-updates`, built 2026-12-16), `mod-menu.json` (422 KB, schema `redfly.rc2-menu/v1`, sorgenti `patchset/<feature>/android/redfly/mods/*.java`), `patch-log.json`, `menu-files-ui.json`, wallpaper, guide ZIP, licenze.
- **CONFERMATO** — nel manifesto **un solo** elemento RedFly: `provider redfly.mods.UpdateApkProvider` (`dji.go.v5.redfly.update`).
- **PROBABILE** — il resto dell'APK è DJI Fly Android 1.21.18 originale, con hook (`UsageHooks`, `PatchEvents`, `KvBridge`) che iniettano le mod in `DJIApplication`/SDK `uav/*`.

## 3. Inventario iOS — IPA decriptato `com.dji.golite_v1.21.18_und3fined.ipa`

| Voce | Valore | Confidenza |
|---|---|---|
| Bundle / nome | `com.dji.golite` / "DJI Fly" | CONFERMATO |
| Versione | `CFBundleShortVersionString 1.21.18`, `CFBundleVersion 1306` (≠ versionCode Android 3132440: numerazioni diverse) | CONFERMATO |
| Contenuto | **Un solo** `Payload/DJI Fly.app` (12.327 entry), binario principale **392.139.632 B**, 45 Framework, 1 appex (`BackgroundDownloadExtension`, WidgetKit), 90 sottocartelle (bundle, 19 `.lproj`), `Watch/UAVWatch Watch App.app` | CONFERMATO |
| Architettura | **Solo arm64** (thin, non fat), `cputype 0x0100000C`, `cpusubtype 0` → **arm64, non arm64e**; `UIRequiredDeviceCapabilities: [arm64]` | CONFERMATO |
| **Decriptazione** | `LC_ENCRYPTION_INFO_64` (0x2C): **`cryptid=0` in tutti i 46 binari** (principale + 44 framework/appex), `cryptsize` residuo ma `cryptid=0` → **decriptato** | CONFERMATO |
| Build | Xcode 26.5 (build 17F42), SDK `iphoneos26.5`, `MinimumOSVersion 13.0`; framework DJI min iOS 13, terze parti (Facebook 17.4.0) min iOS 12 | CONFERMATO |
| Firma | `LC_CODE_SIGNATURE` presente in tutti i binari + `_CodeSignature/CodeResources` (4,27 MB). **Ma nessun `embedded.mobileprovision`** → identità firmataria, entitlements, team ID: **NON DETERMINATO** (serve `codesign -dvv` su macOS) | CONFERMATO (presenza) / NON DETERMINATO (chi/entitlements) |
| UI | iPhone: **solo landscape**; iPad: tutte le orientazioni; `UIDeviceFamily [1,2]`; Scenes disabilitate (1 scena, `SceneDelegate`); background modes: `audio`, `bluetooth-central`, `external-accessory` | CONFERMATO |
| Connessione drone | External Accessory: `com.dji.video/protocol/common/logiclink/fly`; Bonjour `_uavfly._tcp`; Wi-Fi Aware `_media-sync._udp`; AccessorySetupKit Wi-Fi; Bluetooth + Local Network + Location/Motion/Camera/Mic/Photo | CONFERMATO |
| Localizzazioni | 17 lingue + Base (`zh-Hans/Hant, en, fr, ja, de, ko, es, it, ru, pt-BR, pt, pl, tr, id, th, ar, nl`) | CONFERMATO |
| RedFly / AppGuard | Zero occorrenze `RedFly`/`redfly`/`und3fined`/`AppGuard` nel binario principale → **IPA pulito DJI** | CONFERMATO |
| SDK DJI iOS | Framework DJI (`UAVAppService`, `UAVAPPBusiness`, `LogicSystem`, `UAVPlayback`, `UAVFlightRestrict`, `HNN`, `effect-sdk*`, `ml_*`, `mrtc_core`, `ilink_live`…) + terze parti (AFNetworking 4.0.1, Facebook, Aliyun OSS, MKMediaEditor, MNN 3.1.2, OpenCV). **Nessun progetto Xcode sorgente** nell'IPA. | CONFERMATO |

**Implicazione chiave (CONFERMATO):** su iOS la base DJI (volo, camera, mappa, editor, account, cloud) **esiste già** nel binario decriptato. Da portare sono **solo le 49 feature RedFly** (§5), non DJI Fly. Riscrivere l'app in Swift da zero sarebbe un progetto diverso e molto più grande (PROBABILE: 12–24 mesi).

## 4. Mappatura Android → iOS

| Strato Android | Strato iOS proposto | Confidenza |
|---|---|---|
| `classes23.dex` + `redfly/mods/*.java` (89 classi) | Dylib `RedFlyMods.framework` (ObjC/Swift) caricata via `LC_LOAD_DYLIB` | PROBABILE (da validare hook) |
| `libredfly_mods.so` JNI (43 entry) | Stessi simboli in C/ObjC++ nel dylib, hook via runtime ObjC (`method_exchangeImplementations`, swizzle) + patch byte Mach-O dove serve | PROBABILE |
| `DJIApplication` / `UsageHooks` / `PatchEvents` | `+load` nel dylib + patch al `main`/`SceneDelegate` (punto di ingresso da confermare in Fase 2) | NON DETERMINATO (punto esatto) |
| `assets/redfly/mod-menu.json` + `menu-files-ui.json` | Copiati tali e quali nel bundle iOS (JSON già piattaforma-indipendente) | CONFERMATO (formato) |
| `UpdateApkProvider` + `PhoneUpdate`/`PhoneInstaller` (install APK) | iOS: **impossibile installare IPA da sé** → update via AltStore/Sideloadly/TestFlight + link in-app | CONFERMATO (limite iOS) |
| Mappe: `MapTiles`/`Maps` (Esri/Google/Gaode/Tencent/Yandex, offline) | Stessi provider HTTP/tile in iOS (DJI iOS già ha mappa: verificare se riusabile) | PROBABILE |
| Parametri: `ParameterEditor`/`KvBridge` (`.dhp`, key-value DJI) | Stesso protocollo KV via SDK iOS `uav/*` (nomi classi da mappare) | NON DETERMINATO |
| `LanVideo` (RTMP/LAN) | Stesso RTMP, socket iOS; verifica `NSLocalNetworkUsageDescription` (già presente) | PROBABILE |
| `assets/redfly/wallpapers` | Copia in bundle iOS | CONFERMATO |
| Firma APK `DJI Fly Mod v6` | `codesign` Apple Development + provisioning (entitlements da estrarre) | NON DETERMINATO (entitlements) |

### Feature RedFly (da `build.json` + JNI + classi) — 49 in `build.json`, 89 classi, 43 JNI

`mod_settings, wallpaper_pack, settings_help, license_copy, fpv_immersive, map_sources, yandex_maps, parameter_editor, preference_defaults, offline_maps, find_my_drone_maps, flight_record_decrypt, log_encryption, gimbal_calibration, obstacle_recovery, esc_reset, waypoint_lite, offline_downloads, mod_about, updates, connection_guide_zip, aircraft_gps, wind_hud, battery_hud, aircraft_led, flight_modes, clean_fpv, hand_landing, aircraft_reboot, aircraft_power, guest_start, guest_flight, location_connect, app_region, radio_region, region_gps, lte_4g, lte_bind, altitude_limit, fcc_power, lan_video, rtmp_no_audio, interconnect_lock, rc_button_actions, hdmi, autonomous_waypoints, activetrack_limit, usage_telemetry`

> **NON DETERMINATO:** comportamento esatto di ciascuna (serve decompilare `classes23.dex` + leggere `patch-log.json`/`mod-menu.json` in Fase 2). L'elenco sopra è **nomi**, non specifiche.

## 5. Architettura iOS proposta (Fase 2+)

```
GitHub repo (progetto/)
├── .github/workflows/build.yml      # runner macos-26 (o 15): unzip IPA → patch → codesign → IPA
├── RedFlyMods/                      # ObjC/Swift dylib (89 classi → moduli per feature)
├── patches/                         # patch Mach-O (offset/symbol, versionati per build 1306)
├── assets/redfly/                   # JSON + wallpaper copiati dall'APK (hash-verificati)
└── docs/                            # questo piano + report Fase 2
```

Pipeline: `unzip IPA → estrai entitlements (codesign -d) → inserisci LC_LOAD_DYLIB RedFlyMods → patch hook → firma inside-out (framework → appex → app) → zip → artifact IPA`.
Firma: certificato Apple Development + provisioning in Secrets GitHub (`repo/workflow` già OK, account `Nunu00`).
**NON DETERMINATO:** se l'IPA decriptato accetta re-firma senza DJI Activation (verifica server-side firma?). Test su iPhone fisico in Fase 5.

## 6. Piano completo (dopo approvazione)

| Fase | Lavoro | Effort (PROBABILE) |
|---|---|---|
| 2. Reverse | Decompila `classes23.dex` (jadx), `patch-log.json`, entitlements iOS, punti hook ObjC, protocollo KV/mappe | 2–4 settimane |
| 3. Core | Dylib + menu RedFly + `+load` + 1 feature pilota (es. `BatteryHud`) su iPhone | 3–5 settimane |
| 4. Feature | Le 49 feature per gruppi (HUD, parametri, mappe, volo, LTE, update) | 8–16 settimane |
| 5. Build/firma/test | Actions macOS, firma, test iPhone fisico + drone reale | 2–3 settimane + fix |

Totale PROBABILE: **4–7 mesi** (1 sviluppatore), di cui il rischio principale è Fase 2 (hook DJI iOS non documentati).

## 7. Rischi

| Rischio | Impatto | Probabilità | Mitigazione |
|---|---|---|---|
| Entitlements/firma DJI Activation blocca re-firma | Alto | Media | Fase 2: estrai entitlements + test firma prima di scrivere feature |
| Hook ObjC DJI iOS diversi da Android | Alto | Alta | Fase 2 reverse prima di Fase 3 |
| DJI aggiorna 1.21.18 → patch non applicano | Medio | Alta | Patch per-offset versionate, CI che testa su build 1306 |
| Update in-app impossibile su iOS | Medio | Certa | AltStore/TestFlight, link in-app |
| iOS min 13 vs Xcode 26.5 (runner macos-26) | Basso | Media | Pin runner + SDK nel workflow |
| `arm64` non `arm64e` su iPhone recenti | Medio | Bassa | NON DETERMINATO: test su device fisico (Fase 5) |

## 8. NON DETERMINATO (da chiudere in Fase 2, prima di scrivere feature)

1. Entitlements, team ID, identità firmataria dell'IPA. 2. Punto di ingresso/hook esatti in DJI Fly iOS. 3. Specifica comportamento delle 49 feature. 4. Localizzazioni Android (resources.arsc obfuscato). 5. Compatibilità DJI Activation con binario ri-firmato. 6. Se `Watch/UAVWatch` va portato. 7. Locali iOS del menu RedFly (JSON ha chiavi `mod_settings.*`: da dove vengono le stringhe iOS?).

## 9. Decisioni da approvare (rispondo con `question` dopo questo piano)

1. Scope: **solo 49 mod** (base DJI già nell'IPA) o anche riscrittura DJI? 2. Target: iPhone solo, min iOS 13 o più alto? 3. Firma: Apple ID personale (sideload) o Developer $99/TestFlight? 4. Repo GitHub: nome/owner (`Nunu00/redfly-ios`?). 5. Budget effort: 4–7 mesi PROBABILE accettabile?

---

### Evidenze

`inventario/00_zip-inventario.txt`, `01_apk-manifest.json`, `01b_apk-AndroidManifest.xml`, `02_ipa-Info.plist.json`, `03_ipa-macho.json`, `03_macho-cert-dex.txt`, `04_ipa-PrivacyInfo.json`, `05_ipa-Info-dettaglio.json`, `06_ipa-frameworks-plist.json`, `07_apk-cert-openssl.txt`, `09_apk-dex-prefix.json`, `10_appguard.txt`, `11_appguard2.txt`, `12_redfly-mods-jni.txt`, `13_redfly-classes23-top.txt`, `14_locali-e-mod.txt` · script: `scripts/inventario*.py`, `appguard*.py`.
