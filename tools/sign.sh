#!/bin/bash
# Fase 3: firma inside-out con Apple ID personale (scadenza 7 giorni, sideload).
# Env: TEAM_ID (es. ABCDE12345), IDENTITY="Apple Development: Nome (TEAM_ID)"
set -euo pipefail
APP="${1:?app path}"; TEAM="${TEAM_ID:?}"; ID="${IDENTITY:?}"
ENT="$APP/Frameworks/RedFlyMods.framework/RedFlyMods.entitlements.plist"
cat > "$ENT" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>application-identifier</key><string>${TEAM}.com.dji.golite</string>
<key>com.apple.developer.team-identifier</key><string>${TEAM}</string>
<key>aps-environment</key><string>production</string>
<key>com.apple.developer.applesignin</key><array><string>Default</string></array>
<key>com.apple.developer.networking.HotspotConfiguration</key><true/>
<key>com.apple.developer.networking.wifi-info</key><true/>
<key>com.apple.developer.wifi-aware</key><array><string>Subscribe</string></array>
<key>com.apple.external-accessory.wireless-configuration</key><true/>
<key>get-task-allow</key><true/>
</dict></plist>
EOF
# 1) Frameworks (inside-out), 2) appex, 3) app
find "$APP/Frameworks" -name "*.framework" -maxdepth 1 -print0 | while IFS= read -r -d '' fw; do
  codesign --force --sign "$ID" --timestamp=none "${fw}/${fw##*/}" 2>/dev/null || true
done
codesign --force --sign "$ID" --timestamp=none --entitlements "$ENT" "$APP/Frameworks/RedFlyMods.framework"
find "$APP" -name "*.appex" -print0 | while IFS= read -r -d '' ax; do codesign --force --sign "$ID" --timestamp=none "$ax"; done
codesign --force --sign "$ID" --timestamp=none --entitlements "$ENT" "$APP"
codesign --verify --deep --strict --verbose=2 "$APP"
echo "Firmato OK (team $TEAM)"
