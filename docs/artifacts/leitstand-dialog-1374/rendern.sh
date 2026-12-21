#!/bin/sh
# Rendert Heute, Entwurf A, B und C hell (für den PO) und dunkel (nur Eigenprüfung). Aufruf: sh rendern.sh
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; D=$(cd "$(dirname "$0")" && pwd)
for v in heute a b c c-text c-gross c-ueb; do for t in hell dunkel; do
 "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=1400,820 --screenshot="$D/$v-$t.png" "file://$D/entwurf.html?v=$v&t=$t" >/dev/null 2>&1
done; done
