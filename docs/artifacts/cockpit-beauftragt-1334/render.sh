#!/bin/sh
# Rendert den Entwurf zu #1334 hell und dunkel, ohne Fenster, vier Bilder gleichzeitig (erfundene Daten).
cd "$(dirname "$0")" || exit 1
{ for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  for v in heute a b; do echo "v=$v$H $v-$t 1440,1000"; echo "v=$v&r$H $v-rechts-$t 1440,1000"; done
  echo "v=zustaende$H zustaende-$t 1100,640"
done; } | xargs -P 4 -L 1 sh -c 'P=$(mktemp -d)
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --user-data-dir="$P" --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="$3" "file://$PWD/entwurf.html?$1" 2>/dev/null
s=$?; rm -rf "$P"; exit $s' _
