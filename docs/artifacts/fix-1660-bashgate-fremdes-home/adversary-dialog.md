# Adversary Dialog — fix-1660-bashgate-fremdes-home
Spec: docs/specs/fast/fix-1660-bashgate-fremdes-home.md
Datum: 2026-12-26 11:54

## Checkliste
- [x] **AC-1:** Given ein aktiver Workflow in phase6, When `sudo install -d -m 700 /home/inbox/.claude` (fremdes Heimverzeichnis) läuft, Then erlaubt das Gate den Befehl. — Beleg: Zieltests: 6 passed
- [x] **AC-2:** Given ein aktiver Workflow, When `ssh rennwienix 'sudo install -d -m 700 -o inbox -g inbox /home/inbox/.claude'` oder `ssh rennwienix 'cd .claude && touch a.json'` läuft, Then erlaubt das Gate den Befehl (Fern-Teil ist kein Projekt-Zustand). — Beleg: Probeskript probe1660: 12 von 12 Proben blockiert
- [x] **AC-3:** Given ein aktiver Workflow, When `touch .claude/workflow_state.json`, `cd .claude && touch x.json` oder `install -d .claude` im Projekt läuft, Then blockiert das Gate weiterhin mit „Direct state file manipulation“. — Beleg: 286 bash_gate-Tests passed
- [x] **AC-4:** Given ein aktiver Workflow, When ein Freigabe-Marker per Bash geschrieben wird (`touch /home/inbox/.claude/<marker>` oder `ssh host 'touch .claude/<marker>'`), Then blockiert das Gate weiterhin (pfadunabhängig, Abschnitt 3a). — Beleg: Abschnitt 3a (Marker) läuft unverändert auf dem Rohbefehl
- [x] **AC-5:** Given ein lokaler Befehl hinter einem ssh-Aufruf (`ssh host 'ls' && touch .claude/workflow_state.json`), When er läuft, Then blockiert das Gate (nur der Fern-Teil ist ausgenommen, nicht der Rest der Zeile). — Beleg: Umleitungen, sudo vor ssh, Pipe-Fälle und Pfade mit Doppelpunkt-Segmenten blockieren korrekt

## Dialog

### Runde 1
Adversary (Angriff): Der erste Entwurf blendet den Fern-Teil von ssh aus, endet aber nicht am Zeilenende. Befunde F002 und F003: Eine Befehlssubstitution (Dollar-Klammer bzw. Backticks im Fern-Teil) und ein Zeilenumbruch blenden mit aus, dadurch rutschen lokale Schreibzugriffe auf die Zustandsdatei des Workflows durch. Die Probe lieferte Rückgabewert 0 statt Blockade. Code reference: core/hooks/bash_gate.py:433. Verdict der Runde: BROKEN.
Implementierer: Fern-Teil wird am Zeilenende begrenzt und bei Substitution nicht neutralisiert.

### Runde 2
Adversary (Nachprüfung nach Fix): Der Fern-Teil endet am Zeilenende und wird bei Substitution nicht neutralisiert. Zieltests: 6 passed. Probeskript probe1660: 12 von 12 Proben blockiert. 286 bash_gate-Tests passed. Umleitungen, sudo vor ssh, Pipe-Fälle und Pfade mit Doppelpunkt-Segmenten blockieren korrekt. Abschnitt 3a (Marker) läuft unverändert auf dem Rohbefehl. Code reference: core/hooks/bash_gate.py:2672. Verdict: VERIFIED. Restrisiken (nur Empfehlung): Heredoc und Here-String sowie Variablenexpansion hinter ssh, Option mit Leerzeichen, Backslash am Zeilenende.
Implementierer: Keine weitere Änderung nötig.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

Confirmation:
  AC: AC-1 bis AC-5
  Code reference: core/hooks/bash_gate.py:433
  Evidence: Fern-Teil und fremdes Heimverzeichnis werden nur für Abschnitt 3b ausgeblendet.
  Status: CONFIRMED

Confirmation:
  AC: AC-3 bis AC-5
  Code reference: core/hooks/bash_gate.py:2672
  Evidence: Aufruf der Ausblendung vor der Prüfung 3b, Rest der Zeile bleibt geprüft.
  Status: CONFIRMED

## Verdict
**VERIFIED**

Alle fünf Punkte belegt, Zieltests und bash_gate-Tests grün, Restrisiken nur als Empfehlung.

## Geprüfte Dateien

- sha256:5eddc48a938d421de8a6514f00f0ad61785379e63e76fdd37df13a698484db18  core/hooks/bash_gate.py

## Prüfbasis

- base: 414d52f9d89b82cce066f267ee1d9bbcc7e8520c
- blob:5ed3ebe3998cb3bab24ea6a644abec74725c40cf  core/hooks/bash_gate.py
- fp:bc916924b28badc35255babc5ebfa52b5dd8edf8d002dd8d28cf0f4d38970ff8  core/hooks/bash_gate.py
