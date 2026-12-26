#!/bin/bash
# Installiert den Plugin-Aufraeumer (#1664) als launchd-Dienst (macOS), Lauf einmal pro Stunde.
# Aufruf: scripts/install_plugin_cleanup_service.sh [Pfad/zu/plugin_cleanup.py]
# Ohne Argument: Marktplatz-Ordner des Plugins (wird bei Updates mitgezogen),
# sonst versionierter Plugin-Cache, sonst dieses Repo.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
sc="${1:-}"
if [ -z "$sc" ]; then
  p="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));k=next((k for k in d.get("plugins",{}) if k.startswith("agent-os-openspec@")),"");m=os.path.expanduser("~/.claude/plugins/marketplaces/"+k.split("@",1)[-1]) if k else "";print(m if m and os.path.isfile(m+"/core/hooks/plugin_cleanup.py") else (d["plugins"][k][0]["installPath"] if k else ""))' 2>/dev/null || true)"
  if [ -n "$p" ]; then sc="$p/core/hooks/plugin_cleanup.py"; else sc="$here/core/hooks/plugin_cleanup.py"; fi
fi
[ -f "$sc" ] || { echo "Nicht gefunden: $sc" >&2; exit 1; }
# Python wie bei den Hooks (PATH der Sitzung), nicht das launchd-PATH-Python (/usr/bin/python3 ist 3.9).
py="${PLUGIN_CLEANUP_PYTHON:-$(command -v python3 || true)}"
[ -n "$py" ] || { echo "Kein python3 im PATH (mind. 3.10 noetig)" >&2; exit 1; }
"$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "Python $py ist zu alt (mind. 3.10 noetig)" >&2; exit 1; }
target="$HOME/Library/LaunchAgents/com.henemm.plugin-cleanup.plist"
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
sed -e "s|__SCRIPT__|$sc|" -e "s|__PYTHON__|$py|" -e "s|__HOME__|$HOME|g" \
  "$here/scripts/launchd/com.henemm.plugin-cleanup.plist" > "$target"
launchctl bootout "gui/$(id -u)/com.henemm.plugin-cleanup" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$target"
echo "Plugin-Aufraeumer installiert: $target -> $py $sc (Log: ~/Library/Logs/plugin-cleanup.log)"
