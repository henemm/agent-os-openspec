#!/bin/sh
# Rendert jede Entwurfsseite hell und dunkel als PNG (1600x1000).
cd "$(dirname "$0")" || exit 1
python3 bau.py || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for n in heute entwurf-1-buehne entwurf-2-projektwand entwurf-3-stadtplan; do
  "$C" --headless --disable-gpu --hide-scrollbars --screenshot="$PWD/$n-dunkel.png" --window-size=1600,1000 "file://$PWD/$n.html" 2>/dev/null
  "$C" --headless --disable-gpu --hide-scrollbars --screenshot="$PWD/$n-hell.png" --window-size=1600,1000 "file://$PWD/$n.html?hell" 2>/dev/null
done
ls -1 *.png
