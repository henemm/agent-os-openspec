# Adversary Dialog — nachpruefung-altdialog-1598
Spec: docs/specs/fast/nachpruefung-altdialog-1598.md
Datum: 2026-12-25 14:42

## Checkliste
- [x] **AC-1:** Given ein Dialog mit Hash-Block, aber ohne `## Prüfbasis`, genau einem VERIFIED und einem Prüfling, dessen Hash abweicht / When `recheck_due` läuft / Then liefert es True und der `agent_spawn_gate` lässt den neuen Dialog zu.
- [x] **AC-2:** Given derselbe Altdialog, aber alle Hashes stimmen / When `recheck_due` läuft / Then False (kein Eigen-Fall ohne Abweichung öffnet ohne Prüfbasis etwas).
- [x] **AC-3:** Given ein Altdialog ohne Prüfbasis mit Abweichung und zwei VERIFIED / When `recheck_due` läuft / Then False (Limit #578 bleibt).
- [x] **AC-4:** Given ein Dialog mit Prüfbasis / When `recheck_due` läuft / Then unverändertes Verhalten (#1006, #1081, #1598 Fremdrepo).

## Dialog

### Runde 1
**Adversary:** Kann ein Altdialog ohne Prüfbasis fälschlich öffnen und das Limit #578 umgehen? `_deviating_entries` liefert jetzt auch ohne Prüfbasis die Abweichungen; `_recheck_due` entscheidet bei `rebase is None` mit `bool(deviating) and own`. Beweis gefordert für zwei VERIFIED, keine Abweichung, fremden Workflow, nicht-dict wf.
**Implementierer:** Zwei VERIFIED → False (`test_altdialog_mit_zwei_verified_bleibt_zu`, Gate gesperrt); keine Abweichung → False (`test_altdialog_ohne_abweichung_bleibt_zu`); fremder/kein Workflow → False vor der Auswertung (`test_zweifel_und_fremder_workflow_sperren`); Exceptions fängt `recheck_due`. 41 Tests grün. Code reference: core/hooks/adversary_dialog.py:1062-1072 (`_recheck_due`), core/hooks/adversary_dialog.py:1019 (`if not entries`).

### Runde 2
**Adversary:** Dialog ohne Hash-Block oder Artefakt, andere Aufrufer von `_deviating_entries`, Chronicle-Dateien, unveränderter Pfad mit Prüfbasis (AC-4)? Befund F001 (LOW, edge_case): ein kaputter oder vor dem Hash-Block stehender `## Prüfbasis`-Block wird wie ein Altdialog behandelt; nur durch Manipulation erreichbar, Limit #578 bleibt.
**Implementierer:** Ohne Artefakt/Hash-Block weiter `([], None)`, damit False (core/hooks/adversary_dialog.py:1014-1019). Einziger weiterer Aufrufer tests/test_issue_1456_chronicle_paths.py:52 unverändert grün. Chronicle-Abweichungen werden weiter gefiltert (core/hooks/adversary_dialog.py:1025). Pfad mit Prüfbasis unverändert (core/hooks/adversary_dialog.py:1072-1082), #1006/#1081/#1598-Fremdrepo grün. F001: bewusst hingenommen, entspricht der Spec („ohne Prüfbasis“), keine Unterscheidung „Block fehlt“ vs. „kaputt“.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:933
  Description: Kaputter oder vor dem Hash-Block stehender `## Prüfbasis`-Block wird wie ein Altdialog behandelt und kann bei einem VERIFIED plus Abweichung die Nachprüfung öffnen.
  Spec requirement: Spec: „Fehlt die Prüfbasis, aber der Dialog hat einen Hash-Block“.
  Conflict: Nur durch Manipulation erreichbar, Limit #578 bleibt; bewusst hingenommen, nicht blockierend.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/adversary_dialog.py:1068
  Evidence: test_altdialog_ohne_pruefbasis_mit_abweichung_oeffnet_nachpruefung: recheck_due True, Gate offen
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/adversary_dialog.py:1071
  Evidence: test_altdialog_ohne_abweichung_bleibt_zu: False, Gate gesperrt
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/adversary_dialog.py:1071
  Evidence: test_altdialog_mit_zwei_verified_bleibt_zu: False, Gate gesperrt (Limit #578)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/adversary_dialog.py:1072
  Evidence: Pfad mit Pruefbasis unveraendert; #1006/#1081/#1598-Fremdrepo-Tests gruen (41 passed)
  Status: CONFIRMED

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert; Altdialog ohne Prüfbasis entsteht nur aus Dialogen vor 4.118.8.

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 41 passed, 0 failed (gezielt)
Edge cases: Ohne Hash-Block/Artefakt, fremder Workflow, zwei VERIFIED, Chronicle; nur F001 LOW
Regressions: None found
Checklist: 4/4 points proven

## Geprüfte Dateien

- sha256:56a693fc292e14eb215b66aaa57ab2e05005f179d1486b56eb1ee6ca5d65f12a  core/hooks/adversary_dialog.py

## Prüfbasis

- base: e2a35f7f2ec86c9d52a413e93f44e9872c11fac8
- blob:2f4189969985f60fa260f8e329c7165df65594e7  core/hooks/adversary_dialog.py
- fp:b12c792f29dbbeba1d913b2ab6ba66c00531eb610e0b087eccab7de8858bbb04  core/hooks/adversary_dialog.py
