#!/usr/bin/env bash
# Echtes Claude Code mit erfundenem Verlauf (#1693): zwei Bilder mit kleiner Schrift, darunter die Lupe aus
# diesem Stand. Ohne Anmeldung, ohne Anfrage. Mit „fern“ läuft die Sitzung als zweiter Nutzer auf einem per
# ssh angebundenen Rechner (hc machine), das Fenster bleibt hier. Nur in der Wegwerf-Umgebung.
set -euo pipefail
[ "${GITHUB_ACTIONS:-}" = true ] || { echo "Nur auf dem GitHub-Rechner." >&2; exit 1; }
sid=33333333-2222-4333-8444-555555555555

if [ "${1:-}" = daten ]; then # als Nutzer der Sitzung
  mkdir -p ~/probe && cd ~/probe
  for n in 1 2; do
    { echo "Prüfbild $n: kleine Schrift, 13 Punkt"
      seq -f "Zeile %02g: Diese Zeile muss im ganzen Fenster lesbar sein, 0O 1lI 5S 8B." 1 34; } |
      convert -size 1300x760 xc:white -font DejaVu-Sans -fill black -pointsize 13 -annotate +30+30 @- "bild$n.png"
  done
  python3 "$2/tests/herdr_fenster/verlauf.py" "$PWD" "$sid" "$PWD/bild1.png" "$PWD/bild2.png"
  jq -n --arg w "$PWD" '{hasCompletedOnboarding: true, theme: "light",
    projects: {($w): {hasTrustDialogAccepted: true, hasCompletedProjectOnboarding: true}}}' > ~/.claude.json
  # Wie auf den echten Rechnern: Klicks kommen nur im Vollbildmodus an, über ssh nicht von selbst.
  mkdir -p ~/.claude && echo '{"tui": "fullscreen"}' > ~/.claude/settings.json
  exit
fi

repo=$(cd "$(dirname "$0")/../.." && pwd) heim=$HOME rechner=()
sudo npm install -g @anthropic-ai/claude-code > /dev/null
sudo sed -i 's/rights="none" pattern="@\*"/rights="read" pattern="@*"/' /etc/ImageMagick-6/policy.xml
# `sips` gibt es nur auf dem Mac: Ersatz mit derselben Ausgabe.
printf '%s\n' '#!/bin/sh' 'for f; do :; done' \
  'identify -format "  pixelWidth: %w\n  pixelHeight: %h\n" "$f"' > ~/.local/bin/sips
chmod +x ~/.local/bin/sips
if [ "${1:-}" = fern ]; then
  sudo sed -i '/^XDG_/d' /etc/environment # zeigt sonst auch für den zweiten Nutzer auf Ordner des ersten
  sudo useradd -m -s /bin/bash fern
  heim=/home/fern
  sudo cp -r "$repo" "$heim/repo"
  repo=$heim/repo
  sudo chown -R fern "$repo"
  mkdir -p ~/.ssh
  ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
  sudo install -d -m 700 -o fern "$heim/.ssh"
  sudo install -m 600 -o fern ~/.ssh/id_ed25519.pub "$heim/.ssh/authorized_keys"
  sudo chmod 755 "$heim"
  sudo systemctl start ssh
  ssh-keyscan localhost > ~/.ssh/known_hosts 2> /dev/null
  hc machine add fern@localhost --name fern --install
  rechner=(--machine fern)
  sudo -iu fern env GITHUB_ACTIONS=true bash "$repo/tests/herdr_fenster/lupe.sh" daten "$repo"
else
  bash "$0" daten "$repo"
fi
# Klick auf den Dateinamen: Auf dem Mac ruft Claude Code `open -R -- <Pfad>` aus dem Suchpfad auf, den die Mod
# setzt; unter Linux bittet es mit dem Suchpfad vom Start den Dateimanager. Hier wird daraus derselbe Mac-Aufruf.
printf '%s\n' '#!/bin/sh' 'for a; do case $a in array:string:file://*) pfad=${a#array:string:file://} ;; esac; done' \
  "exec '$repo/hooks/klick/bin/open' -R -- \"\$pfad\"" | sudo install -m 755 /dev/stdin /usr/local/bin/dbus-send
# DISPLAY: Ohne Bildschirm öffnet Claude Code beim Klick auf einen Dateinamen nichts; ein Mac hat immer einen.
# Den neuen Rechner kennt das Fenster erst nach einigen Sekunden.
for versuch in $(seq 15); do
  herdr-app do space.new --name Lupe "${rechner[@]}" --folder "$heim/probe" --argv "$(jq -nc --arg r "$repo" --arg s "$sid" \
    '["env","ANTHROPIC_AUTH_TOKEN=erfunden","ANTHROPIC_BASE_URL=http://127.0.0.1:9","DISPLAY=:99","claude","--plugin-dir",$r,"--resume",$s]')" && exit
  sleep 2
done
hc machine ls
exit 1
