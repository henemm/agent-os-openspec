#!/bin/sh
# Rendert Entscheidungsstapel und Cockpit (Übersicht, Projekt aufgeschlagen, beide nebeneinander) hell und dunkel.
cd "$(dirname "$0")" || exit 1
python3 cockpit.py || exit 1
C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
bild() { "$C" --headless --disable-gpu --hide-scrollbars --screenshot="$PWD/$2.png" --window-size=1600,1000 "file://$PWD/$1" 2>/dev/null; }
for t in dunkel hell; do
  bild "ansicht-1-stapel.html?$t" "ansicht-1-stapel-$t"
  bild "ansicht-2-cockpit.html?$t" "ansicht-2-cockpit-$t"
  bild "ansicht-2-cockpit.html?$t&detail" "ansicht-2-cockpit-detail-$t"
  bild "ansicht-2-cockpit.html?$t&neben" "ansicht-beide-$t"
done
ls -1 ansicht-*.png
