#!/bin/sh
# Rendert den Entwurf zu #1317 hell und dunkel (erfundene Daten).
cd "$(dirname "$0")" || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size=1440,920 "file://$PWD/entwurf.html?$1" 2>/dev/null; }
for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  bild "v=s2&g=status$H" "a-projekt-status-$t"
  bild "v=s2&g=rechner$H" "a-projekt-rechner-$t"
  bild "v=s2&g=epic$H" "a-projekt-epic-$t"
  bild "v=s3&g=status$H" "a-epic-status-$t"
  bild "v=b&g=status$H" "b-epic-status-$t"
done
