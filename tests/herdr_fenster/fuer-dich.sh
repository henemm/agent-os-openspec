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
  exit
fi

repo=$(cd "$(dirname "$0")/../.." && pwd) heim=$HOME rechner=()
if [ "${1:-}" = nachfolgerin ]; then
  prev=$(hc ls --json | jq -r '.terminals[] | select(.cwd | endswith("/probe")) | .address')
  herdr-app do space.new --name Nachfolgerin --folder "$heim/probe" --argv "$(jq -nc --arg r "$repo" --arg p "PATH=$heim/.local/bin:$PATH" --arg v "OPENSPEC_HANDOFF_PREV_PANE=$prev" \
    '["env",$p,$v,"ANTHROPIC_AUTH_TOKEN=erfunden","ANTHROPIC_BASE_URL=http://127.0.0.1:8099","claude","--plugin-dir",$r,"Arbeite am Fahrplan weiter."]')"
  exit
fi
sudo npm install -g @anthropic-ai/claude-code > /dev/null
nohup python3 "$repo/tests/herdr_fenster/antworten.py" 8099 > herdr-fenster/antworten.log 2>&1 &
if [ "${1:-}" = fern ]; then
  source "$repo/tests/herdr_fenster/fern.sh"
  sudo -iu fern env GITHUB_ACTIONS=true bash "$repo/tests/herdr_fenster/fuer-dich.sh" daten
else
  bash "$0" daten
fi
# Den neuen Rechner kennt das Fenster erst nach einigen Sekunden.
for versuch in $(seq 15); do
  herdr-app do space.new --name Probe "${rechner[@]}" --folder "$heim/probe" --argv "$(jq -nc --arg r "$repo" --arg p "PATH=$heim/.local/bin:$PATH" \
    '["env",$p,"ANTHROPIC_AUTH_TOKEN=erfunden","ANTHROPIC_BASE_URL=http://127.0.0.1:8099","claude","--plugin-dir",$r]')" && exit
  sleep 2
done
hc machine ls
exit 1
