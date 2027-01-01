#!/usr/bin/env bash
# Echtes Claude Code mit erfundenen Antworten (#1779) für „Für dich“: Probeordner, Ersatz-Server, Sitzung.
# Mit „fern“ läuft sie auf einem zweiten Rechner. „stand“ gibt die Ablagen aus, „nachfolgerin“ startet neben der
# laufenden Sitzung eine, an die sie übergeben hat (#1781). Nur in der Wegwerf-Umgebung.
set -euo pipefail
[ "${GITHUB_ACTIONS:-}" = true ] || { echo "Nur auf dem GitHub-Rechner." >&2; exit 1; }

if [ "${1:-}" = stand ]; then
  sudo bash -c 'cat /home/*/.openspec/fuer-dich/*.json'
  exit
fi
if [ "${1:-}" = daten ]; then # als Nutzer der Sitzung
  mkdir -p ~/probe && cd ~/probe
  jq -n --arg w "$PWD" '{hasCompletedOnboarding: true, theme: "light",
    projects: {($w): {hasTrustDialogAccepted: true, hasCompletedProjectOnboarding: true}}}' > ~/.claude.json
  convert -size 900x1200 xc:steelblue -fill white -gravity center -pointsize 130 -annotate 0 Blau fahrplan-blau.png # erfundene Entwürfe (#1784)
  convert -size 900x1200 xc:seagreen -fill white -gravity center -pointsize 130 -annotate 0 Grün fahrplan-gruen.png
  jq -n --arg w "$PWD" '{hook_event_name: "PostToolUse", tool_name: "SendUserFile", cwd: $w, tool_input:
    {files: ["fahrplan-blau.png", "fahrplan-gruen.png"], caption: "Zwei Entwürfe für den Fahrplan", status: "normal"}}' > zeigen.json
  echo "python3 '$(cd "$(dirname "$0")/../.." && pwd)/core/hooks/herdr_needs_you.py' < zeigen.json && echo gezeigt" > zeigen.sh
  exit
fi
if [ "${1:-}" = originale-weg ]; then # die gezeigten Dateien verschwinden, die Karte behält ihre Bilder (#1784)
  sudo bash -c 'rm -v /home/*/probe/fahrplan-*.png'
  exit
fi
if [ "${1:-}" = speicher ]; then
  sudo bash -c 'ls /home/*/.openspec/fuer-dich/bilder'
  exit
fi

repo=$(cd "$(dirname "$0")/../.." && pwd) heim=$HOME rechner=()
if [ "${1:-}" = nachfolgerin ]; then
  prev=$(hc ls --json | jq -r '.terminals[] | select(.cwd | endswith("/probe")) | .address')
  herdr-app do space.new --name Nachfolgerin --folder "$heim/probe" --argv "$(jq -nc --arg r "$repo" --arg p "PATH=$heim/.local/bin:$PATH" --arg v "OPENSPEC_HANDOFF_PREV_PANE=$prev" \
    '["env",$p,$v,"ANTHROPIC_AUTH_TOKEN=erfunden","ANTHROPIC_BASE_URL=http://127.0.0.1:8099","claude","--plugin-dir",$r,"Arbeite am Fahrplan weiter."]')"
  exit
fi
# `sips` gibt es nur auf dem Mac: Ersatz mit derselben Ausgabe.
mkdir -p ~/.local/bin
printf '%s\n' '#!/bin/sh' 'for f; do :; done' \
  'identify -format "  pixelWidth: %w\n  pixelHeight: %h\n" "$f"' > ~/.local/bin/sips
chmod +x ~/.local/bin/sips
sudo npm install -g @anthropic-ai/claude-code > /dev/null
nohup python3 "$repo/tests/herdr_fenster/antworten.py" 8099 > herdr-fenster/antworten.log 2>&1 &
if [ "${1:-}" = fern ]; then
  source "$repo/tests/herdr_fenster/fern.sh"
  sudo -iu fern env GITHUB_ACTIONS=true bash "$repo/tests/herdr_fenster/fuer-dich.sh" daten
else
  bash "$repo/tests/herdr_fenster/fuer-dich.sh" daten
fi
# Den neuen Rechner kennt das Fenster erst nach einigen Sekunden.
for versuch in $(seq 15); do
  herdr-app do space.new --name Probe "${rechner[@]}" --folder "$heim/probe" --argv "$(jq -nc --arg r "$repo" --arg p "PATH=$heim/.local/bin:$PATH" \
    '["env",$p,"ANTHROPIC_AUTH_TOKEN=erfunden","ANTHROPIC_BASE_URL=http://127.0.0.1:8099","claude","--allowedTools=Bash(sh zeigen.sh)","--plugin-dir",$r]')" && exit
  sleep 2
done
hc machine ls
exit 1
