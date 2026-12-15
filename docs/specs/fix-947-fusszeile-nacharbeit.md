---
entity_id: fix-947-fusszeile-nacharbeit
type: module
created: 2026-12-15
updated: 2026-12-15
status: draft
version: "1.0"
tags: [endstate, ship-status, sweep]
---

# Fußzeile Phase 8 ohne PR: Nacharbeit (#947)

## Approval

- [ ] Approved

## Purpose

Der Ausgang `skipped` (Issue zu, kein PR) darf ungesicherte Arbeit nie als erledigt melden, und Altfälle mit `ship_status: open` werden selbsttätig aufgeräumt, statt ewig „Läuft noch“ zu zeigen.

## Source

- **File:** `core/hooks/workflow.py`, `core/hooks/session_banner.py`
- **Identifier:** `_endstate_outcome`, `_reconcile_unshipped_commits`, neu `_reconcile_unsecured_work`, neu `cmd_ship_sweep`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `_endstate_reconcile` / `_reconcile_pr_any` | Funktion | bestehender Abgleich je Stand |
| `_git_out` | Funktion | Git-Abfragen |
| `session_banner.py` | Hook | SessionStart, startet den Sweep losgelöst |

## Scope

- **Affected Files:** `core/hooks/workflow.py`, `core/hooks/session_banner.py`, `docs/befehle/60-validate.md`, `tests/test_ship_sweep_947.py` (neu), CHANGELOG/plugin.json
- **Estimated Changes:** ~85 LoC App-Code

## Implementation Details

1. `_reconcile_unsecured_work(projekt, n)` liefert „ungesichert“, wenn (a) `git status --porcelain --untracked-files=no` im Projektordner nicht leer ist, (b) der ausgecheckte Zweig (nicht Hauptzweig) Commits außerhalb `origin/main` hat, oder (c) ein lokaler Zweig mit der Issue-Nummer als ganzer Zahl im Namen Commits außerhalb `origin/main` hat. Git-Fehler gelten als „unbekannt“ (fail-safe: Stand bleibt `open`).
2. `_endstate_outcome` setzt `skipped` nur, wenn weder `_reconcile_unshipped_commits` noch `_reconcile_unsecured_work` etwas finden.
3. `workflow.py ship-sweep`: geht alle Stände in phase8/archiviert mit `ship_status: open` durch (höchstens 20 je Lauf), ruft je Stand `_endstate_reconcile`, gibt nur Zähler aus (`done`, `skipped`, `open`), idempotent, Fehler pro Stand werden verschluckt.
4. `session_banner.py` startet `ship-sweep` losgelöst (Popen, ohne Warten, fail-open).
5. Doku `60-validate.md` nennt `skipped` für Analyse- und Betriebsaufträge.

## Expected Behavior

- **Input:** Stand `phase8_complete`, `ship_status: open`, Issue geschlossen, kein PR.
- **Output:** sauber → `skipped` (✅); ungesichert → bleibt `open`; PR gemergt → `done`.
- **Side effects:** Sweep schreibt nur `ship_status` und archiviert wie `endstate`.

## Known Limitations

- Arbeit in fremdem Worktree ohne Issue-Nummer im Zweignamen bleibt unsichtbar (wie die `#N`-Regel).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [x] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [x] Die sieben Altfälle auf dem Server sind nach Release aufgeräumt (Beleg per Lauf)
- [x] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Issue geschlossen, kein PR, und eine geänderte tracked Datei im Projektordner / When `endstate` läuft / Then bleibt `ship_status` `open` und die Fußzeile meldet kein ✅.
  - Test: tests/test_ship_sweep_947.py::test_dirty_bleibt_open
- **AC-2:** Given Issue geschlossen, kein PR, ausgecheckter Zweig mit Commit außerhalb `origin/main` ohne `#N` im Betreff / When `endstate` läuft / Then bleibt der Stand `open`.
  - Test: tests/test_ship_sweep_947.py::test_zweig_voraus_bleibt_open
- **AC-3:** Given lokaler Zweig mit der Issue-Nummer im Namen und Commits außerhalb `origin/main` / When `endstate` läuft / Then bleibt der Stand `open`.
  - Test: tests/test_ship_sweep_947.py::test_zweig_mit_nummer_bleibt_open
- **AC-4:** Given sauberer Ordner, Issue geschlossen, kein PR / When `endstate` läuft / Then wird `skipped` gesetzt und die Fußzeile meldet ✅ (kein Rückschritt).
  - Test: tests/test_ship_sweep_947.py::test_sauber_wird_skipped
- **AC-5:** Given Stände mit PR gemergt, ohne PR sauber, Issue offen, gh-Fehler / When `ship-sweep` läuft / Then werden `done` und `skipped` gesetzt, die anderen bleiben `open`, ein zweiter Lauf ändert nichts.
  - Test: tests/test_ship_sweep_947.py::test_sweep_raeumt_auf_idempotent
- **AC-6:** Given SessionStart / When `session_banner.py` läuft / Then wird der Sweep losgelöst gestartet, und ein Startfehler bricht den Hook nie ab.
  - Test: tests/test_ship_sweep_947.py::test_banner_startet_sweep_failopen

## Test Plan

- `pytest -n 4 tests/test_ship_sweep_947.py tests/test_endstate_ohne_pr_947.py tests/test_endstate_abgleich_927.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung des bestehenden Abgleichs aus #927/#947; Alternative „nie automatisch skipped“ verworfen, weil Altfälle dann nie weggehen.
