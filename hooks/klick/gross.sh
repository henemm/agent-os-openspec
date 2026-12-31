#!/bin/sh
# Ruft die Großansicht im Fenster des Nutzers (#1693): $1 Terminal, $2 Marke. Exit 0, sobald die App die
# Marke abgeholt hat (höchstens rund 5 s), sonst nimmt das Skript sie zurück und endet mit 1.
PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
hc label "$1" "openspec.bild=$2" >/dev/null || exit 1
i=0
while [ $i -lt 25 ]; do
  sleep 0.2
  hc get --json "$1" | grep -q '"openspec.bild"' || exit 0
  i=$((i + 1))
done
hc label "$1" openspec.bild= >/dev/null
exit 1
