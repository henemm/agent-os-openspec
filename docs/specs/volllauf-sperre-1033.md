---
entity_id: volllauf-sperre-1033
type: feature
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
workflow: volllauf-sperre-1033
tags: [qa_gate, pytest, nebenlaeufigkeit, server]
---

# Volläufe auf demselben Server laufen nacheinander (Issue #1033)

## Approval

- [ ] Approved

## Purpose

Zwei gleichzeitige Volläufe überlasten den Server (4 Kerne, 8 GB): wechselnde Tests reißen ihre Zeitgrenze, jeder rote Lauf kostet 35 bis 48 Minuten Wiederholung (henemm/gregor_zwanzig#3884). Neu nimmt jeder angemeldete Volllauf eine rechnerweite Sperre; der zweite wartet sichtbar und startet von selbst.

## Source

- **File:** `core/hooks/volllauf_sperre.py` (neu), `core/hooks/qa_gate.py`, `tests/conftest.py`, `config.yaml`
- **Identifier:** `belegen`, `pytest_anmelden`, `status`; `qa_gate._run_mode`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.py waiting` (#550) | CLI | Warten in Workflow-Zustand und herdr-Seitenleiste zeigen |
| `fcntl.lockf` | Kernel-Sperre | endet mit dem haltenden Prozess |
| henemm/gregor_zwanzig#3884 | issue | Anlass, meldet Gregor danach an |

## Scope

- **Affected Files:** `core/hooks/volllauf_sperre.py`, `core/hooks/qa_gate.py`, `tests/conftest.py`, `config.yaml`, Doku und Version
- **Estimated Changes:** ~220 LoC

## Implementation Details

- Ablage `~/.openspec/volllauf/` (Test-Override `OPENSPEC_VOLLLAUF_DIR`): `sperre.lock` (`fcntl.lockf`, nie gelöscht), `halter.json` und `warten-<pid>.json` nur zur Anzeige.
- `belegen(projekt, melden)`: erster Versuch sofort; belegt → Meldung sofort und alle 5 Minuten, neuer Versuch alle 2 Sekunden. Hält **derselbe** Halter länger als 90 Minuten (`OPENSPEC_VOLLLAUF_MAX`), läuft der Wartende mit deutlicher Meldung ohne Sperre los. Wechselt der Halter, zählt die Frist neu.
- `OPENSPEC_VOLLLAUF_PID` nennt Kindprozessen den Lauf, unter dem sie laufen; lebt er, wird nicht erneut belegt.
- Nur Linux. Kein `fcntl`, nicht beschreibbarer Ordner oder anderer Fehler: Lauf startet ohne Sperre, mit Hinweis.
- `qa_gate.serial_run` (Standard `false`): `_run_mode` belegt vor `run_and_capture` und gibt danach frei; die Zeitgrenze beginnt erst mit dem Testlauf. Während des Wartens steht der Grund per `workflow.py waiting` im Workflow.
- `pytest_anmelden(config, projekt)` für `pytest_configure`: belegt nur beim Volllauf, also wenn mindestens ein Ziel ein Ordner ist und weder `-k`, `--collect-only`, `--help`/`--version` noch ein xdist-Worker vorliegt. Freigabe am Laufende.
- `python3 volllauf_sperre.py status` nennt Halter und Wartende.

## Expected Behavior

- **Input:** zwei angemeldete Volläufe beliebiger Projekte desselben Benutzers auf demselben Linux-Rechner.
- **Output:** der zweite meldet, worauf er wartet, und startet nach dem Ende des ersten.
- **Side effects:** Ordner `~/.openspec/volllauf/`.

## Acceptance Criteria

- AC-1: Given ein Prozess hält die Sperre, When ein zweiter Prozess `belegen` für ein anderes Projekt aufruft, Then startet dessen Arbeit erst nach der Freigabe; die beiden Arbeitszeiträume überlappen nicht.
- AC-2: Given ein belegter Server, When ein Lauf wartet, Then nennt seine Ausgabe sofort Projekt, Prozessnummer und Laufzeit des Halters, und `status` zeigt Halter und Wartenden; bei `qa_gate.py --run` steht der Grund zusätzlich als `waiting_on` im Workflow und ist nach dem Warten wieder leer.
- AC-3: Given der Halter wird mit SIGKILL beendet, When ein Lauf wartet, Then startet dieser innerhalb weniger Sekunden, auch wenn `halter.json` oder ein Kindprozess des Halters übrig ist.
- AC-4: Given derselbe Halter hält die Sperre länger als die Höchstdauer, When ein Lauf wartet, Then startet dieser trotzdem und meldet deutlich, dass er ohne Sperre läuft und welcher Prozess hängt; eine übrig gebliebene Anzeige eines toten Halters löst das nie aus.
- AC-5: Given `qa_gate.serial_run: true` und eine Wartezeit länger als `run_timeout`, When die Sperre frei wird, Then läuft der Testbefehl mit voller Zeitgrenze und das Urteil ist VERIFIED; ohne `serial_run` wartet `qa_gate.py --run` nie.
- AC-6: Given ein Lauf hält die Sperre, When er selbst einen weiteren angemeldeten Volllauf als Kindprozess startet, Then läuft dieser sofort ohne Warten.
- AC-7: Given die Sperre ist belegt, When pytest mit einzelnen Testdateien, `-k` oder `--collect-only` startet, Then wartet es nicht; ein Lauf über Testordner wartet.
- AC-8: Given kein Linux oder ein nicht beschreibbarer Ablageordner, When ein Volllauf startet, Then läuft er ohne Sperre und ohne Absturz.

## Test Plan

`tests/test_volllauf_sperre_1033.py`, alles mit echten Prozessen und eigenem `OPENSPEC_VOLLLAUF_DIR`, keine Attrappen:

- [ ] Test 1: GIVEN zwei Prozesse mit Zeitstempeln WHEN beide belegen THEN überlappen die Zeiträume nicht (AC-1)
- [ ] Test 2: GIVEN gehaltene Sperre WHEN Lauf und `qa_gate.py --run` warten THEN Meldung, `status` und `waiting_on` nennen den Halter, danach leer (AC-2)
- [ ] Test 3: GIVEN Halter mit geforktem Kind WHEN SIGKILL THEN startet der Wartende (AC-3)
- [ ] Test 4: GIVEN Höchstdauer 1 s WHEN derselbe Halter bleibt THEN Start mit Meldung; tote Anzeige mit altem Zeitstempel löst nichts aus (AC-4)
- [ ] Test 5: GIVEN `run_timeout` kürzer als die Wartezeit WHEN frei THEN VERIFIED; ohne `serial_run` kein Warten (AC-5)
- [ ] Test 6: GIVEN haltender Lauf WHEN Kindprozess belegt THEN sofort (AC-6)
- [ ] Test 7: GIVEN belegte Sperre WHEN pytest mit Datei, `-k`, `--collect-only`, Ordner THEN wartet nur der Ordnerlauf (AC-7)
- [ ] Test 8: GIVEN anderes Betriebssystem oder unbeschreibbarer Ordner WHEN belegen THEN Lauf ohne Absturz (AC-8)

## Known Limitations

- Gilt je Benutzerkonto (Sitzungen auf dem Server laufen alle als derselbe Benutzer). Nicht angemeldete Projekte warten nicht und lassen nicht warten.
- Keine feste Reihenfolge unter mehreren Wartenden.
- Wer einen wartenden Lauf in eine eigene kurze Zeitgrenze (`timeout 570`) packt, bricht ihn ab; die Wartemeldung sagt das.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion oben ist durch einen automatischen Test belegt
- [ ] Zwei echte Volläufe auf dem Server laufen nachweislich nacheinander
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)
