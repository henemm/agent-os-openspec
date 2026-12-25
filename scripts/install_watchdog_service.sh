#!/bin/bash
# Installiert den Prozess-Waechter (#462) als launchd-Dienst (macOS), Lauf einmal pro Minute.
# Aufruf: scripts/install_watchdog_service.sh [Pfad/zu/process_watchdog.py]
# Ohne Argument: Marktplatz-Ordner des Plugins (wird bei Updates mitgezogen),
# sonst versionierter Plugin-Cache, sonst dieses Repo.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
wd="${1:-}"
if [ -z "$wd" ]; then
  p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));k=next((k for k in d.get("plugins",{}) if k.startswith("agent-os-openspec@")),"");m=os.path.expanduser("~/.claude/plugins/marketplaces/"+k.split("@",1)[-1]) if k else "";print(m if m and os.path.isfile(m+"/core/hooks/process_watchdog.py") else (d["plugins"][k][0]["installPath"] if k else ""))' 2>/dev/null || true)"
  if [ -n "$p" ]; then wd="$p/core/hooks/process_watchdog.py"; else wd="$here/core/hooks/process_watchdog.py"; fi
fi
[ -f "$wd" ] || { echo "Nicht gefunden: $wd" >&2; exit 1; }
# Python wie bei den Hooks (PATH der Sitzung), nicht das launchd-PATH-Python
# (/usr/bin/python3 ist 3.9; bash_gate.py braucht 3.10+, der Waechter liefe still leer).
py="${WATCHDOG_PYTHON:-$(command -v python3 || true)}"
[ -n "$py" ] || { echo "Kein python3 im PATH (mind. 3.10 noetig)" >&2; exit 1; }
"$py" -c 'import sys; sys.path.insert(0, sys.argv[1]); import bash_gate' "$(dirname "$wd")" \
  || { echo "Python $py kann bash_gate nicht laden (mind. 3.10 noetig)" >&2; exit 1; }
target="$HOME/Library/LaunchAgents/com.henemm.process-watchdog.plist"
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
sed -e "s|__WATCHDOG__|$wd|" -e "s|__PYTHON__|$py|" -e "s|__HOME__|$HOME|g" \
  "$here/scripts/launchd/com.henemm.process-watchdog.plist" > "$target"
launchctl bootout "gui/$(id -u)/com.henemm.process-watchdog" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$target"
echo "Waechter installiert: $target -> $py $wd (Log: ~/Library/Logs/process-watchdog.log)"
