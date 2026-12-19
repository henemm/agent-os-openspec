#!/bin/sh
# Rendert den Entwurf zu #1282 hell und dunkel (erfundene Daten).
cd "$(dirname "$0")" || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="${3:-1440,920}" "file://$PWD/entwurf.html?$1" 2>/dev/null; }
for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  bild "v=heute$H" "heute-$t"
  bild "v=heute&r=1$H" "heute-rechts-$t"
  bild "v=a$H" "a-$t"
  bild "v=a&auf=1$H" "a-ausgeklappt-$t"
  bild "v=a&r=1$H" "a-rechts-$t"
  bild "v=a&r=2$H" "rechts-alternative-$t"
  bild "v=b$H" "b-$t"
  bild "v=bausteine$H" "bausteine-$t" 1100,640
done
