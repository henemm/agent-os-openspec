# Adversary Dialog — 928-hilfe-ohne-wirkung
Spec: docs/specs/fast/hilfe-ohne-wirkung-928.md
Datum: 2026-12-15

## Checkliste
- [x] **AC-1:** `--help` und `-h` hinter jedem Unterbefehl in `COMMANDS` zeigen nur Hilfe, Exit 0, und der Zustandsordner `.claude/workflows` ist vorher und nachher byte-gleich.
- [x] **AC-2:** `workflow.py start --help` und `start -h` legen keinen Workflow an; `start -x` (Name mit führendem `-`) endet mit BLOCKED und Exit 1 ohne Zustandsänderung.
- [x] **AC-3:** `workflow.py abandon --reason --help` und `abandon -x` brechen nichts ab (BLOCKED, Exit 1); `abandon "echte Begründung"` funktioniert unverändert.
- [x] **AC-4:** Ein Test läuft über alle Schlüssel von `COMMANDS` in einem Wegwerf-Projekt mit aktivem Workflow und belegt AC-1 für jeden; bestehende Tests bleiben grün.

## Dialog

### Runde 1
**Adversary:** Wegwerf-Projekt mit aktivem Workflow, Hash über das ganze Projektverzeichnis (ohne .git). Aufgerufen: abandon/start/waiting/add-artifact/complete/status/switch/claim/retro/batch/cleanup-stale-locks je mit --help und -h; start -x, start foo --help, abandon -x, abandon --reason -x, abandon --reason "-- weil", abandon --reason "".
Ergebnis: alle Hilfe-Aufrufe Exit 0, Hash unverändert; start -x / abandon -x BLOCKED Exit 1, Hash unverändert; `abandon --reason --help` zeigt Hilfe Exit 0 (bewusste Abweichung, AC-1 Vorrang). Regression: `start a-b` (Bindestrich im Namen) ok, `abandon "echte Begründung"` und `abandon --reason "ok -h text"` brechen korrekt ab.
**Implementierer:** n/a (Prüfung ohne Rückfrage).

### Runde 2
**Adversary:** Randfälle: Freitext, der exakt `-h`/`--help` ist (waiting -h, add-artifact x -h, abandon --reason --help) liefert Hilfe statt Wirkung; nur exakte Token, Begründungen mit eingebettetem "-h" bleiben unberührt. Das ist nach Spec so gewollt und praktisch irrelevant (kein Skill nutzt solche Argumente; grep leer). Hilfetext ist minimal, entspricht aber dem Spec-Umfang. `reset` ist kein Befehl in COMMANDS (Unknown command, kein Seiteneffekt). Volle Suite: 5552 passed, 9 skipped, 0 failed (docs/artifacts/928-hilfe-ohne-wirkung/test-run-output.txt); neuer Test 129 passed.
**Implementierer:** n/a.

### Confirmation C-1
Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:8363
  Evidence: Prüfung vor dem Dispatch in main(); Hash-Vergleich in Wegwerf-Projekt über 11 Unterbefehle unverändert, Exit 0.
  Status: CONFIRMED

### Confirmation C-2
Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:3969
  Evidence: start -x BLOCKED Exit 1, Hash gleich; start --help/-h zeigt nur Hilfe; start a-b funktioniert weiter.
  Status: CONFIRMED

### Confirmation C-3
Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:5574
  Evidence: abandon -x, abandon --reason -x, --reason "-- weil" BLOCKED Exit 1; abandon "echte Begründung" archiviert wie zuvor. `abandon --reason --help` zeigt Hilfe Exit 0, nichts abgebrochen (bewusste Abweichung, Wirkung = keine).
  Status: CONFIRMED

### Confirmation C-4
Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:8285
  Evidence: tests/test_hilfe_ohne_wirkung_928.py parametrisiert über sorted(workflow.COMMANDS.keys()) mit --help/-h und Snapshot-Vergleich; 129 passed; Gesamtsuite 5552 passed, 0 failed.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Tests: 5552 passed, 0 failed, 9 übersprungen
Edge cases: geprüft, keine gebrochen (einzige Abweichung bewusst: abandon --reason --help zeigt Hilfe)
Regressions: keine
Checklist: 4/4 points proven

## Geprüfte Dateien

- sha256:baad23e98d21f0f34c1ba18abac20ca327c5f4f0f2351472d52fa6283d199bd1  core/hooks/workflow.py

## Prüfbasis

- base: b25360919eeb465d2ab00262e3f90aec662909de
- blob:4d6764e83a866454bbfa9eaf416557641feac958  core/hooks/workflow.py
- fp:458ad192a618e1d3ca9aa42ab0ee71e871d3c0d34b31e8c626ee35b3a5e1f699  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:baad23e98d21f0f34c1ba18abac20ca327c5f4f0f2351472d52fa6283d199bd1  core/hooks/workflow.py

## Prüfbasis

- base: b25360919eeb465d2ab00262e3f90aec662909de
- blob:4d6764e83a866454bbfa9eaf416557641feac958  core/hooks/workflow.py
- fp:458ad192a618e1d3ca9aa42ab0ee71e871d3c0d34b31e8c626ee35b3a5e1f699  core/hooks/workflow.py
