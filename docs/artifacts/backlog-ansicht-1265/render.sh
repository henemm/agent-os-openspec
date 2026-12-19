#!/bin/sh
# Rendert die Entwürfe zu #1265/#1266 hell und dunkel (erfundene Daten).
cd "$(dirname "$0")" || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="${3:-1280,820}" "file://$PWD/entwurf.html?$1" 2>/dev/null; }
for t in dunkel hell; do
  bild "v=a&$t" "a-gliederung-$t"
  bild "v=a&z=ziehen&$t" "a-ziehen-$t"
  bild "v=a&z=zuordnen&$t" "a-zuordnen-$t"
  bild "v=a&z=filter&$t" "a-filter-$t"
  bild "v=b&$t" "b-tafel-$t"
  bild "v=meldungen&$t" "meldungen-$t" 820,450
done
ls -1 ./*.png
