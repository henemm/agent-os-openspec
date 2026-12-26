# Fast Track: bash_gate 3b sperrt .claude-Pfade fremder Heimverzeichnisse und ssh-Befehle nicht mehr (#1660)

## Approval

- [ ] Approved

## Problem

`core/hooks/bash_gate.py`, Abschnitt 3b („State-integrity“), blockt Schreibbefehle, die einen `.claude`-Pfad nennen, auch wenn der Pfad nicht zum Workflow-Zustand des Projekts gehört: `.claude` unter dem Heimverzeichnis eines anderen Benutzers (`/home/inbox/.claude`) und alles, was innerhalb eines `ssh <rechner> '…'`-Befehls auf dem anderen Rechner läuft. Folge (unified-inbox-app#235): eine Sitzung im Workflow musste anhalten.

## Scope

- `core/hooks/bash_gate.py`: neue Hilfsfunktion, die für Abschnitt 3b (a) `.claude` direkt unter `/home/<u>/` bzw. `/Users/<u>/` eines **anderen** Benutzers (nicht das eigene Heimverzeichnis, nicht der Projektordner) und (b) den Fern-Teil eines `ssh`-Aufrufs (alles nach dem Hostnamen) neutralisiert, bevor die 3b-Prüfungen laufen.
- `tests/test_bash_gate_fremdes_home_ssh_1660.py`: neue Tests.
- `changes/1660-bashgate-fremdes-home.md`: Notizdatei.
- Nicht enthalten: Abschnitt 3a (Freigabe-Marker, pfadunabhängig, bleibt unverändert), Abschnitt 3c, edit_gate.py.

## Definition of Done

Neue Tests sind ohne die Änderung rot und danach grün; bestehende bash_gate-Tests und die volle Suite bleiben grün.

## Acceptance Criteria

- **AC-1:** Given ein aktiver Workflow in phase6, When `sudo install -d -m 700 /home/inbox/.claude` (fremdes Heimverzeichnis) läuft, Then erlaubt das Gate den Befehl.
- **AC-2:** Given ein aktiver Workflow, When `ssh rennwienix 'sudo install -d -m 700 -o inbox -g inbox /home/inbox/.claude'` oder `ssh rennwienix 'cd .claude && touch a.json'` läuft, Then erlaubt das Gate den Befehl (Fern-Teil ist kein Projekt-Zustand).
- **AC-3:** Given ein aktiver Workflow, When `touch .claude/workflow_state.json`, `cd .claude && touch x.json` oder `install -d .claude` im Projekt läuft, Then blockiert das Gate weiterhin mit „Direct state file manipulation“.
- **AC-4:** Given ein aktiver Workflow, When ein Freigabe-Marker per Bash geschrieben wird (`touch /home/inbox/.claude/<marker>` oder `ssh host 'touch .claude/<marker>'`), Then blockiert das Gate weiterhin (pfadunabhängig, Abschnitt 3a).
- **AC-5:** Given ein lokaler Befehl hinter einem ssh-Aufruf (`ssh host 'ls' && touch .claude/workflow_state.json`), When er läuft, Then blockiert das Gate (nur der Fern-Teil ist ausgenommen, nicht der Rest der Zeile).

## Test Plan

- Neue Datei `tests/test_bash_gate_fremdes_home_ssh_1660.py` (Subprozess-Aufbau wie `tests/test_bash_gate_ln_state_407.py`).
- Lauf der bash_gate-Tests und der Vollsuite im venv.
