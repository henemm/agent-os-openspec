#!/bin/sh
# Rendert den gemeinsamen Entwurf zu #1334 und #1331 hell und dunkel, ohne Fenster (erfundene Daten).
# Das Fenster ist 1200 hoch, die Seite 1000: danach oben auf 1000 (2000 Bildpunkte) zuschneiden, sonst fehlt der untere Rand.
# CHROME=<Pfad> setzt den Browser, sonst Google Chrome auf dem Mac.
cd "$(dirname "$0")" || exit 1
export CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
{ for t in dunkel hell; do
  H=""; [ $t = hell ] && H="&hell"
  echo "v=heute$H heute-zu-$t 1440,1200"; echo "v=heute&s=2$H heute-offen-$t 1440,1200"
  for s in 1 2 3; do echo "v=leiste&s=$s$H leiste-$s-$t 1440,1200"; echo "v=mitte&s=$s$H mitte-$s-$t 1440,1200"; done
  echo "v=leiste&ruhig$H leiste-ruhig-$t 1440,1200"
  echo "v=leiste$H leiste-schmal-$t 900,1200"; echo "v=leiste$H leiste-sehr-schmal-$t 680,1200"
  echo "v=mitte$H mitte-schmal-$t 900,1200"; echo "v=woertlich$H leitidee-woertlich-$t 1440,1200"
done; } | xargs -P 3 -L 1 sh -c 'P=$(mktemp -d)
"$CHROME" --headless --disable-gpu --user-data-dir="$P" --hide-scrollbars --force-device-scale-factor=2 --screenshot="$PWD/$2.png" --window-size="$3" "file://$PWD/entwurf.html?$1" 2>/dev/null
s=$?; rm -rf "$P"; exit $s' _
