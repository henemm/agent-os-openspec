#!/bin/sh
# Rendert Heute, Entwurf A und B hell und dunkel. Aufruf: sh rendern.sh
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; D=$(cd "$(dirname "$0")" && pwd)
for v in heute a b; do for t in hell dunkel; do
 "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=1150,520 --screenshot="$D/$v-$t.png" "file://$D/entwurf.html?v=$v&t=$t" >/dev/null 2>&1
done; done
