#!/bin/bash
# Builds owo-ifier.app — a real double-clickable macOS menu bar app.
# The bundle carries the source; a venv in ~/Library/Application Support
# is bootstrapped on first launch (same zero-install story as run.command).
# NOTE: unsigned — one-time Gatekeeper pass, see README §2.
set -e
cd "$(dirname "$0")"

APP="owo-ifier.app"
rm -rf "$APP" owo-ifier-macos.zip
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app"

# ---- icon (icns from showcase/icon.png)
python3 - <<'EOF'
from PIL import Image
import os
img = Image.open("showcase/icon.png")
os.makedirs("icon.iconset", exist_ok=True)
for s in (16, 32, 64, 128, 256, 512):
    img.resize((s, s), Image.LANCZOS).save(f"icon.iconset/icon_{s}x{s}.png")
    img.resize((s * 2, s * 2), Image.LANCZOS).save(f"icon.iconset/icon_{s}x{s}@2x.png")
EOF
iconutil -c icns icon.iconset -o "$APP/Contents/Resources/owo.icns"
rm -rf icon.iconset

# ---- app source
cp owoifier.py owo_tray.py requirements.txt showcase/icon.png showcase/github-mark.png "$APP/Contents/Resources/app/"

# ---- Info.plist (LSUIElement: menu bar only, no Dock icon)
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>owo-ifier</string>
    <key>CFBundleDisplayName</key><string>owo-ifier</string>
    <key>CFBundleIdentifier</key><string>com.jasonilization.owo-ifier</string>
    <key>CFBundleVersion</key><string>1.0.3</string>
    <key>CFBundleShortVersionString</key><string>1.0.3</string>
    <key>CFBundleExecutable</key><string>owo-ifier</string>
    <key>CFBundleIconFile</key><string>owo</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>LSUIElement</key><true/>
    <key>NSHighResolutionCapable</key><true/>
    <key>LSMinimumSystemVersion</key><string>12.0</string>
</dict>
</plist>
PLIST

# ---- launcher script (bootstrap venv on first run)
cat > "$APP/Contents/MacOS/owo-ifier" <<'SCRIPT'
#!/bin/bash
export PYTHONUNBUFFERED=1
RES="$(cd "$(dirname "$0")/../Resources/app" && pwd)"
SUP="$HOME/Library/Application Support/owo-ifier"
VENV="$SUP/venv"
PY="$VENV/bin/python"
LOG="$SUP/launcher.log"
mkdir -p "$SUP"

{
echo "=== owo-ifier launch $(date)"

# pick teh best pytfon avaiwabwe (>= 3.10 wequiwed fow pyobjc 13)
# 3.12 fiwst — teh battwe-tested intewpwetew fow pynput + pyobjc
BEST=""
for C in /opt/homebrew/bin/python3.12 /opt/homebrew/bin/python3.13 \
         /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         /usr/bin/python3; do
    if [ -x "$C" ] && "$C" -c 'import sys; exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
        BEST="$C"; break
    fi
done
if [ -z "$BEST" ]; then
    echo "no python >= 3.10 found"
    /usr/bin/osascript -e 'display alert "owo-ifier needs Python 3.10+" message "No suitable Python was found (macOS ships 3.9, which is too old)." informative text "Install it free:  brew install python   — or from python.org — then open owo-ifier again."' 2>/dev/null
    exit 1
fi
echo "python: $BEST"

# webuiwd teh venv if it's missing ow was made wif an owd pytfon
if [ -x "$PY" ]; then
    V=$("$PY" -c 'import sys; print("%d%02d" % sys.version_info[:2])' 2>/dev/null || echo 0)
    [ "$V" -lt 310 ] 2>/dev/null && { echo "stale venv too old — rebuilding"; rm -rf "$VENV"; }
fi
if [ ! -x "$PY" ]; then
    mkdir -p "$(dirname "$VENV")"
    "$BEST" -m venv "$VENV" || {
        echo "venv creation failed"
        /usr/bin/osascript -e 'display alert "owo-ifier" message "could not create its python environment." informative text "Try deleting the folder  ~/Library/Application Support/owo-ifier  and opening the app again."' 2>/dev/null
        exit 1
    }
fi

# dependencies: wetwy pip 3x — a siwent faiwuwe hewe meant "app wuns but
# does nyothing" (nyo pystray = nyo icon). nyow it's wogged + visibwe.
PIP_OK=0
for i in 1 2 3; do
    if "$PY" -m pip install -q --disable-pip-version-check -r "$RES/requirements.txt"; then
        PIP_OK=1; break
    fi
    echo "pip attempt $i failed — retrying in 5s"
    sleep 5
done
if [ "$PIP_OK" != "1" ]; then
    echo "pip failed 3x — giving up"
    /usr/bin/osascript -e 'display alert "owo-ifier could not download its dependencies" message "The download failed 3 times (network?)." informative text "Check yoww connection and open owo-ifiew again. The wog is at ~/Library/Application Support/owo-ifier/launcher.log"' 2>/dev/null
    exit 1
fi

echo "starting the tray"
exec "$PY" "$RES/owo_tray.py"
} >> "$LOG" 2>&1
SCRIPT
chmod +x "$APP/Contents/MacOS/owo-ifier"

plutil -lint "$APP/Contents/Info.plist"

# ---- dmg (single-file macos asset: open → drag to Applications)
rm -rf dmgstage owo-ifier-macos.dmg
mkdir -p dmgstage
cp -R "$APP" dmgstage/
ln -s /Applications dmgstage/Applications
hdiutil create -volname "owo-ifier" -srcfolder dmgstage -ov -format UDZO \
    -quiet "owo-ifier-macos.dmg"
rm -rf dmgstage
echo "built: $APP  +  owo-ifier-macos.dmg ($(du -kh owo-ifier-macos.dmg | cut -f1))"
