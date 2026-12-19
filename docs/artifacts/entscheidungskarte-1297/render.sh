#!/bin/sh
# Rendert den Entwurf zu #1297 hell und dunkel (erfundene Daten).
cd "$(dirname "$0")" || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="${3:-1440,900}" "file://$PWD/entwurf.html?$1" 2>/dev/null; }
for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  for s in bild frei; do
    bild "v=heute&s=$s$H" "heute-$s-$t"; bild "v=a&s=$s$H" "a-$s-$t"; bild "v=b&s=$s$H" "b-$s-$t"
    bild "v=vergleich&s=$s$H" "vergleich-$s-$t" 1800,650
  done
  for s in ohne gross; do bild "v=a&s=$s$H" "a-$s-$t"; done
done
