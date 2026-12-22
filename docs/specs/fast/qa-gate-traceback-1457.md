# Mini-Spec: qa-gate-traceback-1457 (Issue #1457)

`qa_gate.py --run` wertet jedes `Traceback (` im Testlog als Rot (`_DE_RED_RE`), auch wenn
pytest mit Exit 0 endete und eine echte Schlusszeile meldet. Ein verirrter Hintergrund-Thread
(z. B. Test-HTTP-Server) kippt so einen grünen Volllauf zu BROKEN.

## Scope

- In: `core/hooks/qa_gate.py` (`_evaluate_summary`, `validate_test_output`), Tests.
- Out: Rot-Regeln für Exit ≠ 0, `N failed`, `N errors`, Ausgaben ohne Runner.

## Was ändert sich

- `_evaluate_summary` bekommt `traceback_red` (Standard `True`). Bei `False` zählt `Traceback (`
  nicht als Rot-Evidenz.
- `validate_test_output` setzt `traceback_red=False` nur, wenn `trusted=True` (Gate hat den Lauf selbst
  gemacht, `_judge_run` prüft Exit 0 vorher) UND `_find_pytest_summary_line` eine echte Schlusszeile findet.
  Diese Zeile entscheidet dann über `_evaluate_pytest_summary`.

## Acceptance Criteria

- **AC-1:** Punktezeile + Traceback + `5 passed in 1.00s`, trusted → gültig (VERIFIED).
- **AC-2:** Dieselbe Ausgabe mit `1 failed, 4 passed in 1.00s` → rot.
- **AC-3:** Traceback ohne pytest-Schlusszeile bleibt rot; Traceback mit Schlusszeile ohne trusted bleibt rot.
- **AC-4:** `_judge_run` mit Exit 1 bleibt BROKEN, auch bei grüner Schlusszeile und Traceback.

## Test Plan

Neue Datei `tests/test_qa_gate_traceback_1457.py`: AC-1 bis AC-4 über `validate_test_output` und `_judge_run`.
Dazu `tests/test_qa_gate_deutsch_vitest_1349.py` unverändert grün.

## Definition of Done

Neue Tests grün, #1349-Tests grün, Notizdatei `changes/1457-qa-gate-traceback.md`, Version veröffentlicht.
