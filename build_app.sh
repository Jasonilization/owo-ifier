#!/bin/bash
# builds owo-ifiew.app — a weaw, doubwe-cwickabwe macos app via pyinstawwew.
# evewyfing (pytfon + deps) is bundwed inside: nyo venv, nyo pip, nyo setup.
# unsigned: one-time gatekeepew pass on teh downwoaded copy (weadme §2).
set -e
cd "$(dirname "$0")"

echo "=== icns"
.venv/bin/python - <<'EOF'
from PIL import Image
import os
img = Image.open("showcase/icon.png")
os.makedirs("icon.iconset", exist_ok=True)
for s in (16, 32, 64, 128, 256, 512):
    img.resize((s, s), Image.LANCZOS).save(f"icon.iconset/icon_{s}x{s}.png")
    img.resize((s * 2, s * 2), Image.LANCZOS).save(f"icon.iconset/icon_{s}x{s}@2x.png")
EOF
iconutil -c icns icon.iconset -o owo.icns
rm -rf icon.iconset

echo "=== pyinstawwew"
.venv/bin/pyinstaller --noconfirm --windowed --clean \
    --name "owo-ifier" \
    --icon owo.icns \
    --osx-bundle-identifier "com.jasonilization.owo-ifier" \
    --add-data "showcase/github-mark.png:showcase" \
    --add-data "showcase/icon.png:showcase" \
    owo_tray.py 2>&1 | tail -2

echo "=== pwist: menyu-baw-onwy (nyo dock icon)"
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" \
    dist/owo-ifier.app/Contents/Info.plist 2>/dev/null || \
/usr/libexec/PlistBuddy -c "Set :LSUIElement true" \
    dist/owo-ifier.app/Contents/Info.plist

echo "=== ad-hoc codesygn"
codesign --force --deep -s - dist/owo-ifier.app 2>/dev/null && echo "signed (ad-hoc)"

rm -rf owo-ifier-macos-app.zip
ditto -c -k --sequesterRsrc --keepParent dist/owo-ifier.app owo-ifier-macos-app.zip
echo "built: dist/owo-ifier.app  +  owo-ifier-macos-app.zip ($(du -kh owo-ifier-macos-app.zip | cut -f1))"
