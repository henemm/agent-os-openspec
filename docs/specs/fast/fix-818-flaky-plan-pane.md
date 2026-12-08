# Mini-Spec: Wackelige Tests in test_plan_pane_lifecycle_496 deterministisch (#818)

Issue: #818 · Epic: #734 · Weg: Fast Track

## Befund (nachgestellt 08.12.2026)

- `run_plan_pane_close` (`core/hooks/herdr_bridge.py`) gibt `pane list` hart 0,4 s und
  `pane process-info` 0,3 s (Gesamtbudget 1,0 s, SessionEnd-Kappung ~1,25 s). In Produktion ist
  Herdr ein natives Programm, das reicht.
- Im Test ist Herdr ein Python-Skript (Stub). Unter Last (volle Suite, parallele Sitzungen, künftig
  paralleler Testlauf #605) braucht schon dessen Interpreterstart länger als 0,4 s; der Aufruf wird
  getötet, bevor der Stub protokolliert oder antwortet.
- Nachweis: Mit 0,5 s künstlicher Startverzögerung im Stub schlagen beide beobachteten Fälle
  reproduzierbar fehl: `closes_only_own_pane` (`gesehen []`) und
  `not_delayed_and_close_is_lightweight` Zeile 685 (`of('pane list')` leer). Ohne Verzögerung grün.
- Betroffen ist jeder Test, der `Case.session_end` nutzt und auf ein Ergebnis von Herdr angewiesen ist.

## Acceptance Criteria

Was ändert sich:

- **AC-1:** In `herdr_bridge.py` werden die beiden Zeitgrenzen von `run_plan_pane_close` zu
  Modulkonstanten `PP_CLOSE_LIST_TIMEOUT_S = 0.4` und `PP_CLOSE_OWNS_TIMEOUT_S = 0.3`
  (neben `PP_CLOSE_BUDGET_S`). Werte und Verhalten bleiben gleich.
- **AC-2:** `Case.session_end` startet plan-pane-close über einen kleinen Starter, der `herdr_bridge`
  importiert, für Funktionstests die drei Zeitgrenzen großzügig setzt (Budget 30 s) und
  `run_plan_pane_close()` aufruft. Stdin, Umgebung, Exit-Code und Ausgaben wie beim Hook.
- **AC-3:** Der Zeitbudget-Fall (`close-hang`) läuft mit den echten Grenzen. Ob Herdr aufgerufen
  wurde, belegt ein Aufrufprotokoll des Starters (vor dem Start des Stubs geschrieben), nicht mehr
  das Protokoll des Stubs. Die Dauer misst der Starter um `run_plan_pane_close()` selbst
  (Grenze 1,25 s wie bisher), ohne den Interpreterstart.
- **AC-4:** Nachweis: Mit derselben künstlichen Stub-Startverzögerung (0,5 s) ist die ganze Datei grün;
  ohne Verzögerung ebenfalls; die volle Suite ist grün.
- **AC-5:** CHANGELOG und Version (Patch) angehoben.

## Was darf sich nicht ändern

- Verhalten und Zeitgrenzen von plan-pane-close in Produktion.
- Der Import-Probe-Fall (`close-imports`) läuft weiter über den echten Einstieg (`runpy`).
- Alle übrigen Zusicherungen der Tests (welche Panes geschlossen werden, Workspace-Bezug, fail-open).

## Scope

- `core/hooks/herdr_bridge.py` (zwei Konstanten, ~4 Zeilen)
- `tests/test_plan_pane_lifecycle_496.py` (Starter in `Case.session_end`, close-hang-Fall)
- `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` (Version)

## Test Plan

- RED: Kopie der Testdatei mit 0,5 s Startverzögerung im Stub → `closes_only_own_pane` und
  `not_delayed_and_close_is_lightweight` schlagen fehl (Artefakt).
- GREEN: dieselbe Verzögerung gegen die geänderte Testdatei → ganze Datei grün; ohne Verzögerung grün;
  volle Suite grün.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CI grün, Version veröffentlicht, #818 geschlossen.
