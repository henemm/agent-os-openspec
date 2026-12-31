#!/bin/sh
# Rendert die Entwurfsbilder zu #1768 (Chrome headless, nur hell). CHROME überschreibt den Browser.
cd "$(dirname "$0")" || exit 1
C=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
bild(){ "$C" --headless --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1.5 --window-size="$2" --screenshot="$PWD/$1.png" "file://$PWD/entwurf.html#$1" 2>/dev/null; }
bild vergleich 1912,1860
bild zustaende 1524,1430
