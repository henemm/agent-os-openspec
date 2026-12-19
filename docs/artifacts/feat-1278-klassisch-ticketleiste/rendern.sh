#!/bin/sh
# Rendert die Entwurfsbilder zu #1278 (Chrome headless).
cd "$(dirname "$0")" || exit 1
P=$(mktemp -d)
bild() { "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$P" --allow-file-access-from-files \
  --force-device-scale-factor="$4" --window-size="$3" --screenshot="$PWD/$1" "file://$PWD/entwurf.html?$2" 2>/dev/null; }
for t in hell dunkel; do
  bild "vergleich2-$t.png" "s=vergleich&t=$t" 2908,1025 1
  bild "entwurf-c-$t.png" "s=fenster&v=c&t=$t" 1400,898 1.5
  bild "entwurf-a-$t.png" "s=fenster&v=a&t=$t" 1400,898 1.5
  bild "entwurf-b-$t.png" "s=fenster&v=b&t=$t" 1400,898 1.5
  bild "ausgeblendet-$t.png" "s=fenster&v=aus&t=$t" 1400,898 1
  bild "zustaende2-$t.png" "s=zustaende&t=$t" 1498,650 1.5
done
bild schmal-hell.png "s=fenster&v=schmal&t=hell" 980,898 1
rm -rf "$P"
