#!/bin/sh
# Rendert den Entwurf zu #1784 (Chrome headless, nur hell). CHROME überschreibt den Browser.
cd "$(dirname "$0")" || exit 1
"${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=1.5 --window-size=1180,940 --screenshot="$PWD/vergleich.png" "file://$PWD/entwurf.html" 2>/dev/null
