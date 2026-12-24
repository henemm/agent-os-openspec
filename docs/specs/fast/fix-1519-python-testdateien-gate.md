# Mini-Spec: fix-1519-python-testdateien-gate (Issue #1519)

Das Edit-Gate erkennt Testdateien neben dem Code nur für Go und JS/TS (`TEST_FILE_PATTERNS` in
`core/hooks/hook_utils.py`, #335). Python-Repos mit `test_*.py` neben dem Code werden in
`phase5_tdd_red` gesperrt. Entscheidung (Tech Lead): `test_*.py` und `*_test.py` gelten als Test,
außer in Hook-Ordnern (`hooks/`), weil dort `test_lock_guard.py` ein echter Hook ist.

## Scope

- In: `core/hooks/hook_utils.py` (Muster plus Hook-Ordner-Ausnahme), `tests/test_test_file_patterns_335.py`
  (Python-Fälle umgestellt), Notizdatei `changes/1519-python-testdateien-gate.md`.
- Out: projektweite Erweiterung per Config, `tests_*.py`, `klicktest*.py`, Infrastruktur-Prüfung im
  Edit-Gate (bleibt vor der Testdatei-Freigabe).

## Was ändert sich

1. `is_colocated_test_file` erkennt `test_<name>.py` und `<name>_test.py` (Dateiname, beliebiger Ordner).
2. Liegt ein Pfad in einem Ordner namens `hooks`, gilt die Python-Regel nicht (Hook bleibt Code).
3. Go- und JS/TS-Regeln unverändert; `contest.py`, `latest.py`, `test.ts` bleiben Code.

## Acceptance Criteria

- **AC-1:** `test_parser.py` und `pkg/personal/test_x.py` sowie `pkg/x_test.py` gelten als Testdatei und sind nicht gated.
- **AC-2:** `modules/ios-swiftui/hooks/test_lock_guard.py` und `core/hooks/x_test.py` bleiben gated Code.
- **AC-3:** `contest.py`, `latest.py`, `testing.py` bleiben gated Code; bestehende Go/JS-Fälle bleiben grün.

## Test Plan

- [ ] `tests/test_test_file_patterns_335.py` angepasst, erst rot (alte Erwartung), dann grün.

## Definition of Done

- [ ] Build und betroffene Tests grün, Notizdatei vorhanden, Issue #1519 mit Beleg kommentiert und geschlossen.
