# Mini-Spec: fusszeile-auslieferungsstand (Issue #1021)

Drei Nebenbefunde aus der Gegenprüfung von #1015 (Epic #431): Nach Ausliefern und
Hochstufen gilt der Workflow weiter als ausgeliefert, der Plan zeigt eine erledigte
Auslieferung vor Phase 8 als offen, und ein Rückfall der Fußzeile ist ungetestet.

## Scope

- In: `cmd_upgrade` und `_plan_ship_line` in `core/hooks/workflow.py`, neue Tests,
  CHANGELOG und Versionsnummer.
- Out: Verhalten der Fußzeile aus #1015, Gates, Phasenlogik, Seitenleisten-Layout.

## Umsetzung

- `cmd_upgrade` entfernt dieselben Auslieferungs- und Deploy-Felder wie der
  Phasen-Rücksprung; beide nutzen eine gemeinsame Feldliste.
- `_plan_ship_line` liefert bei `done` auch vor Phase 8 `✔ Ausliefern`.
- Der Rückfall in `_end_state_shipped` bleibt unverändert und bekommt einen Test.

## Acceptance Criteria

- **AC-1:** Nach `ship-status done` im Direkt-Weg und anschließendem `upgrade` enthält der Workflow-Stand weder `ship_status`, `ship_at` noch `ship_note`.
- **AC-2:** Nach diesem `upgrade` meldet die Fußzeile nicht mehr „ausgeliefert“, und der Plan zeigt «Ausliefern» wieder als offen.
- **AC-3:** Bei `ship_status: done` vor Phase 8 zeigt der Plan die Zeile `✔ Ausliefern`; ohne Marker oder mit anderem Stand bleibt sie `○ Ausliefern`.
- **AC-4:** Ein ausgelieferter, nicht abgeschlossener Direkt-Workflow mit Issue-Nummer nennt in der Fußzeile den Befehl `/00-intake #N`.

## Test Plan

`tests/test_ship_upgrade_plan_1021.py`, echter Ablauf über die Befehlszeile nach dem
Vorbild `tests/test_ship_endstate_1015.py`, nur erfundene Namen und Nummern.
AC-1 bis AC-3 zuerst rot; AC-4 sichert bestehendes Verhalten und ist sofort grün.

## Definition of Done

- Die neuen Tests sind vor der Änderung rot (AC-1 bis AC-3) und danach grün.
- Die vollständige Testsuite läuft grün.
- CHANGELOG und Versionsnummer sind nachgeführt.
