# Mini-Spec: fix-1513-qa-stamp-pfad (Issue #1513)

Der Datei-Modus von `qa_gate.py` speichert den Pfad der Ausgabedatei relativ im Stempel.
Die Prüfung in Phase 7 (`workflow.py qa-stamp`) verlangt einen absoluten Pfad und meldet
`QA_STAMP=stale` („liegt außerhalb des Projekts“). Folge: ein unnötiger zweiter Komplettlauf.

## Scope

- In: `core/hooks/qa_gate.py` `_file_mode` speichert `output_path` absolut (`os.path.abspath`).
- Out: Stempel im `--run`-Modus (speichert schon absolut), Prüflogik.

## Acceptance Criteria

- AC-1: Datei-Modus mit relativem Pfad schreibt einen absoluten `output_path` in den Stempel.
- AC-2: `_stamp_output_reason` meldet für diesen Stempel nicht „außerhalb des Projekts“.
- AC-3: Bestehende Datei-Modus-Tests bleiben grün.

## Test Plan

`tests/test_qa_stamp_pfad_absolut_1513.py` (zuerst rot, dann grün) plus die vorhandenen `tests/test_qa_gate*.py`.

## Definition of Done

Test grün, `qa_gate`-Tests grün, CHANGELOG und Version erhöht, ausgeliefert.
