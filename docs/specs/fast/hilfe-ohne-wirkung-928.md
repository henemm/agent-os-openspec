# Mini-Spec: hilfe-ohne-wirkung-928 (Issue #928)

`workflow.py <unterbefehl> --help` führt den Unterbefehl aus: `abandon --help` bricht den aktiven
Workflow ab (Begründung „--help“), `start --help` legt einen Workflow namens `--help` an. Real
passiert (zwei abgebrochene Workflows im Archiv, drei Workflows namens `--help`). Gefunden bei der
Abnahme von Epic #431.

## Scope

- In: zentrale Hilfe-Behandlung in `main()` von `core/hooks/workflow.py`; Ablehnung von
  Optionsnamen in `start` und Options-Begründungen in `abandon`; Test über alle Unterbefehle;
  CHANGELOG, Patch-Version.
- Out: neue Hilfetexte je Unterbefehl, andere Skripte, Umbau der Argumentverarbeitung.

## Was ändert sich

- `main()` prüft vor dem Verteilen: ist `--help` oder `-h` unter den Argumenten eines bekannten
  Unterbefehls, wird nur eine Hilfe ausgegeben (Befehlsname, Aufrufform, Liste der Unterbefehle),
  Exit 0, der Unterbefehl läuft nicht.
- `cmd_start` lehnt einen Namen ab, der mit `-` beginnt (BLOCKED, Exit 1, nichts angelegt).
- `cmd_abandon` lehnt eine Begründung ab, die nur aus einer Option besteht (beginnt mit `-`).

## Acceptance Criteria

- **AC-1:** `--help` und `-h` hinter jedem Unterbefehl in `COMMANDS` zeigen nur Hilfe, Exit 0,
  und der Zustandsordner `.claude/workflows` ist vorher und nachher byte-gleich.
- **AC-2:** `workflow.py start --help` und `start -h` legen keinen Workflow an; `start -x`
  (Name mit führendem `-`) endet mit BLOCKED und Exit 1 ohne Zustandsänderung.
- **AC-3:** `workflow.py abandon --reason --help` und `abandon -x` brechen nichts ab (BLOCKED,
  Exit 1); `abandon "echte Begründung"` funktioniert unverändert.
- **AC-4:** Ein Test läuft über alle Schlüssel von `COMMANDS` in einem Wegwerf-Projekt mit aktivem
  Workflow und belegt AC-1 für jeden; bestehende Tests bleiben grün.

## Test Plan

- Neuer Test `tests/test_hilfe_ohne_wirkung_928.py`: je Unterbefehl aus `COMMANDS` (parametrisiert)
  `--help` und `-h` im Wegwerf-Projekt mit aktivem Workflow; Zustandsordner vorher/nachher gleich.
- Einzeltests für `start --help`, `start -x`, `abandon --reason --help`, `abandon -x` und den
  unveränderten Normalfall `abandon "Begründung"`. Zuerst rot, dann grün.

## Definition of Done

- Alle ACs durch Tests belegt, Gesamttestlauf grün (`pytest -n 4`), CHANGELOG und Version erhöht,
  Issue #928 im selben PR geschlossen.
