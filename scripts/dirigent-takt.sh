#!/bin/bash
# Taktgeber fuer den Dirigent-Dienst (#896, im Plugin seit #1082).
#
# Laeuft per Cron alle 2 Minuten (Einrichtung: docs/dirigent.md). /dirigent
# <Repo> #<Epic> registriert nur den Auftrag in ~/.openspec/dirigent/auftraege.json;
# abgearbeitet wird er von diesem Takt.
#
# Ablauf je Lauf:
#   1. eigenes flock -n (belegt -> "übersprungen", Exit 0, sonst nichts)
#   2. herdr im PATH und antwortet?
#   3. eigener Checkout von agent-os-openspec: fehlt -> git clone,
#      sonst git fetch origin + git reset --hard origin/main
#   4. python3 <checkout>/core/hooks/dirigent.py run, genau einmal
#   5. nur bei Exit 0: Erfolgsstempel beruehren und, falls
#      DIRIGENT_TAKT_HEARTBEAT_URL gesetzt ist, genau einmal pingen
#
# Jeder Fehler: Ursache als Zeile in der Ausgabe, Exit != 0, kein Stempel, kein Ping.
# Ueberwachung von aussen: Alter des Erfolgsstempels oder Heartbeat-Dienst.
#
# Ueberschreibbar:
#   DIRIGENT_TAKT_CHECKOUT  ~/.openspec/dirigent/agent-os-openspec
#   DIRIGENT_TAKT_REPO      https://github.com/henemm/agent-os-openspec.git
#   DIRIGENT_TAKT_STAMP     ~/backups/dirigent-takt.success
#   DIRIGENT_TAKT_LOCK      ~/.openspec/dirigent/takt.lock
#   DIRIGENT_TAKT_HEARTBEAT_URL  optional; ohne sie kein Ping

set -uo pipefail

CHECKOUT="${DIRIGENT_TAKT_CHECKOUT:-$HOME/.openspec/dirigent/agent-os-openspec}"
REPO_URL="${DIRIGENT_TAKT_REPO:-https://github.com/henemm/agent-os-openspec.git}"
STAMP="${DIRIGENT_TAKT_STAMP:-$HOME/backups/dirigent-takt.success}"
LOCK="${DIRIGENT_TAKT_LOCK:-$HOME/.openspec/dirigent/takt.lock}"

fehler() {
    echo "FEHLER: $*"
    exit 1
}

mkdir -p "$(dirname "$LOCK")" || fehler "Sperrverzeichnis $(dirname "$LOCK") nicht anlegbar"
exec 9>"$LOCK" || fehler "Sperrdatei $LOCK nicht offen"
if ! flock -n 9; then
    echo "übersprungen: voriger Takt läuft noch ($LOCK)"
    exit 0
fi

# Cron-PATH ist /usr/bin:/bin; herdr liegt oft in ~/.local/bin (gilt auch fuer dirigent.py).
export PATH="$HOME/.local/bin:$PATH"
HERDR_GEFUNDEN="$(command -v herdr 2>/dev/null)" || HERDR_GEFUNDEN=""
[ -n "$HERDR_GEFUNDEN" ] || fehler "herdr nicht im PATH"
# Unter Cron fehlt HERDR_BIN_PATH (#728); dirigent.py findet herdr sonst nicht.
# Ein von aussen gesetzter Wert bleibt unveraendert.
export HERDR_BIN_PATH="${HERDR_BIN_PATH:-$HERDR_GEFUNDEN}"
# Antwortet herdr nicht, waere jeder Rechner "unerreichbar" und der Lauf traege Erfolg vor.
timeout 10 "$HERDR_BIN_PATH" workspace list >/dev/null 2>&1 9>&- || fehler "herdr ($HERDR_BIN_PATH workspace list) antwortet nicht"

if [ ! -d "$CHECKOUT" ]; then
    mkdir -p "$(dirname "$CHECKOUT")" || fehler "Verzeichnis für Checkout nicht anlegbar"
    git clone -q "$REPO_URL" "$CHECKOUT" 9>&- || fehler "git clone $REPO_URL nach $CHECKOUT gescheitert"
else
    git -C "$CHECKOUT" fetch -q origin 9>&- || fehler "git fetch origin in $CHECKOUT gescheitert"
    git -C "$CHECKOUT" reset -q --hard origin/main 9>&- || fehler "git reset --hard origin/main in $CHECKOUT gescheitert"
fi

# 9>&-: Kindprozesse erben die Sperre nicht (ein langlebiger Nachfahre
# wuerde sonst jeden Folgelauf "übersprungen" lassen).
python3 "$CHECKOUT/core/hooks/dirigent.py" run 9>&-
rc=$?
[ "$rc" -eq 0 ] || fehler "dirigent.py run endete mit Exit $rc"

mkdir -p "$(dirname "$STAMP")" && touch "$STAMP" || fehler "Erfolgsstempel $STAMP nicht setzbar"

HEARTBEAT_URL="${DIRIGENT_TAKT_HEARTBEAT_URL:-}"
if [ -n "$HEARTBEAT_URL" ]; then
    curl -fsS -m 10 -o /dev/null "$HEARTBEAT_URL" 9>&- || echo "WARNUNG: Heartbeat-Ping gescheitert"
fi

echo "ok: dirigent.py run Exit 0"
exit 0
