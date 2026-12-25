---
entity_id: klartext-technik-1568
type: feature
created: 2026-12-25
updated: 2026-12-25
status: draft
version: "1.0"
workflow: klartext-technik-1568
tags: [klartext_gate, stop-hook]
---

# Klartext-Gate erkennt Technikwörter außer Git (Issue #1568)

## Approval

- [ ] Approved

## Purpose

Eine Abschlussmeldung an den PO mit „PR 26 und 33“, „1498 Tests“ und „Gegenprüfung“ ging durch, weil das Gate nur Git-Wörter kennt. Neu hält es zusätzlich Nummern- und Zählmuster, Dateinamen, Pfade, Code-Bezeichner und Workflow-Vokabular an.

## Source

- **File:** `core/hooks/klartext_gate.py`, `tests/test_klartext_gate_1568.py` (neu)
- **Identifier:** `MUSTER_TECHNIK`, `treffer`

## Scope

- **Affected Files:** `core/hooks/klartext_gate.py`, neuer Test, `docs/bedienung.md` (falls das Gate dort steht), Notizdatei
- **Estimated Changes:** ~40 LoC App-Code

## Implementation Details

- Zweites Muster `MUSTER_TECHNIK` neben `MUSTER`, gleiche Ausnahmen (Code, Backticks, Adressen, „Nutzer fragt selbst“, `OPENSPEC_KLARTEXT=0`, fail-open); `treffer` liefert beide Mengen vereint.
- Muster: `PR`/`Pull Request`/`Commit` + Nummer; `<Zahl> Tests` und `Tests grün (<Zahl>)`; Dateinamen mit Endung py, swift, md, json, yml, yaml, sh, ts, js, plist, toml, jsonl; Pfade unter docs/, core/, scripts/, tests/, hooks/, changes/, skills/, .claude/; snake_case-Bezeichner und `name()`; Gegenprüfung, Adversary, Briefing, Arbeitsordner, Spec, „Phase <Zahl>“.
- Nicht gesperrt: Issue-Nummern (#N), Alltagswörter wie „Dienst“, „Phase“ ohne Zahl.
- Meldungen an den Leitstand (`hc send`) sind Werkzeugaufrufe, nicht die Antwort, und bleiben unberührt.
- Messung an 1653 echten Antworten (letzte 150 Sitzungen, lokal, nicht eingecheckt): Nummern 29, Testzahlen 48, Dateinamen 8, Bezeichner 3, Workflow-Wörter 396 Antworten; Treffer sind durchweg echte Technik. Ergebnis kommt als Kommentar ins Issue.

## Acceptance Criteria

- AC-1: Given eine Antwort mit „PR 26 und 33“ oder „1498 Tests“ oder „Gegenprüfung“, When das Gate prüft, Then blockt es und nennt den Treffer.
- AC-2: Given eine Antwort mit Dateiname (`workflow.py`) oder snake_case-Bezeichner außerhalb von Backticks, Then blockt es; innerhalb von Backticks nicht.
- AC-3: Given eine Alltagsantwort („Der Dienst läuft wieder, Ticket #1568 ist erledigt“), Then bleibt sie frei.
- AC-4: Given der Nutzer fragt selbst mit Technikwort, oder `OPENSPEC_KLARTEXT=0`, Then bleibt es frei.

## Test Plan

- `tests/test_klartext_gate_1568.py`: je ein Fall pro AC (Nummern, Testzahlen, Workflow-Wort, Dateiname, Bezeichner, Alltagsantwort, Backticks, Nutzerfrage, Abschaltung).
- Bestehende `tests/test_klartext_gate_582.py` und `tests/test_vorlagen_klartext_597.py` laufen unverändert grün.

## Definition of Done

- Alle ACs durch Tests belegt, Tests zuerst rot, dann grün.
- Messung (Treffer je Muster an echten Antworten) als Kommentar im Issue.
- Notizdatei `changes/1568-klartext-technik.md`, Version veröffentlicht.
