#!/bin/sh
# Rendert die drei Bühnen-Varianten hell und dunkel als PNG (1600x1000); C zusätzlich mit wartender Entscheidung.
cd "$(dirname "$0")" || exit 1
python3 varianten.py || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --screenshot="$PWD/$2.png" --window-size=1600,1000 "file://$PWD/$1" 2>/dev/null; }
for n in variante-a-stapel variante-b-bilanz variante-c-eingabe; do
  bild "$n.html" "$n-dunkel"; bild "$n.html?hell" "$n-hell"
done
bild "variante-c-eingabe.html?karte" variante-c-eingabe-entscheidung-dunkel
bild "variante-c-eingabe.html?hell&karte" variante-c-eingabe-entscheidung-hell
ls -1 variante-*.png
