#!/bin/sh
# Rendert Heute und die Entwürfe A und B hell. Aufruf: sh rendern.sh
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; D=$(cd "$(dirname "$0")" && pwd)
for v in heute a b; do "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=900,880 --screenshot="$D/$v-hell.png" "file://$D/entwurf.html?v=$v" >/dev/null 2>&1; done
