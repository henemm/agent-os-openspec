#!/usr/bin/env bash
# Erfundene Claude-Sitzung für das Prüffenster (#1772): Bereich „Probe“ mit drei erfundenen Bildern
# und einem Verlauf, der sie nennt. Kein Claude, keine Anmeldung. Nur in der Wegwerf-Umgebung.
set -euo pipefail
[ "${GITHUB_ACTIONS:-}" = true ] || { echo "Nur auf dem GitHub-Rechner." >&2; exit 1; }
ordner=$HOME/probe
mkdir -p "$ordner" ~/.claude/sessions ~/.claude/projects/probe ~/.local/bin
n=0
for farbe in steelblue seagreen darkorange; do
  n=$((n + 1))
  convert -size 1200x800 "xc:$farbe" -fill white -gravity center -pointsize 140 -annotate 0 "Bild $n" "$ordner/bild$n.png"
done
# `sips` gibt es nur auf dem Mac: Ersatz mit derselben Ausgabe.
cat > ~/.local/bin/sips <<'S'
#!/bin/sh
for f; do :; done
identify -format '  pixelWidth: %w\n  pixelHeight: %h\n' "$f"
S
chmod +x ~/.local/bin/sips
herdr-app do space.new --name Probe --folder "$ordner"
t=
for _ in $(seq 20); do
  t=$(herdr-app ls | jq -r '[.. | .terminal? // empty | strings][0] // empty')
  [ -z "$t" ] || break
  sleep 0.5
done
pid=$(hc get --json "$t" | jq -r .pid)
echo '{"sessionId":"probe-1772"}' > ~/.claude/sessions/"$pid".json
for n in 1 2 3; do
  jq -nc --arg p "$ordner/bild$n.png" --arg c "$ordner" \
    '{cwd: $c, message: {content: [{type: "tool_use", name: "Read", input: {file_path: $p}}]}}'
done > ~/.claude/projects/probe/probe-1772.jsonl
echo "Terminal $t, Prozess $pid"
