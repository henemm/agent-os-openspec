#!/bin/sh
# Rendert das Entwurfsbild zu #1707 (Chrome headless, nur hell). CHROME überschreibt den Browser.
cd "$(dirname "$0")" || exit 1
C=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
"$C" --headless --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1.5 --window-size=1480,1500 --screenshot="$PWD/entwurf-hell.png" "file://$PWD/entwurf.html" 2>/dev/null
