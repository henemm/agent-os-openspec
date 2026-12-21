#!/bin/sh
# Rendert Heute und die Entwürfe A und B hell. Aufruf: sh rendern.sh (CHROME=<Pfad> überschreibt den Browser)
C=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}; D=$(cd "$(dirname "$0")" && pwd)
for s in heute:230 a:520 b:520; do v=${s%:*}; w=940; [ $v = heute ] && w=1060; "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=${w},${s#*:} --screenshot="$D/$v-hell.png" "file://$D/entwurf.html?v=$v" >/dev/null 2>&1; done
