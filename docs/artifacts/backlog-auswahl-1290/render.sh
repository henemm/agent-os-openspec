#!/bin/sh
# Rendert den Entwurf zu #1290 hell und dunkel (erfundene Daten).
cd "$(dirname "$0")" || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="${3:-1280,820}" "file://$PWD/entwurf.html?$1" 2>/dev/null; }
for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  bild "v=heute&s=epic$H" "heute-$t"
  for s in keine projekt epic issue issue2 filter unvollst; do bild "v=a&s=$s$H" "a-$s-$t"; done
  bild "v=b&s=epic$H" "b-epic-$t"
  bild "v=zeilen$H" "zeilen-$t" 1000,520
  bild "v=meldungen$H" "meldungen-$t" 900,560
done
