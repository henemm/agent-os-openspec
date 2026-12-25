# Mini-Spec: spawn-gate-nachpruefung-1643 (Issue #1643)

Ein Merge mit dem neuesten Hauptstand ändert den geprüften Stand und macht nach einem VERIFIED
die Nachprüfung fällig (`recheck_due`). Hatte die Gegenprüfung vorher schon dreimal BROKEN
ergeben, sperrt `agent_spawn_gate.limit_reached` den Start trotzdem; es bleibt nur das
PO-`override` für einen reinen Merge.

## Scope

- In: `limit_reached` in `core/hooks/agent_spawn_gate.py`, neue Tests, Notizdatei.
- Out: Regel „nach VERIFIED ist Schluss“ ohne fällige Nachprüfung, Drei-BROKEN-Sperre ohne VERIFIED zuletzt, `override`-Logik.

## Was ändert sich

Ist das letzte zählende Urteil VERIFIED und die Nachprüfung fällig, wird genau ein weiterer
Start erlaubt, unabhängig von früheren BROKEN. Nach dem VERIFIED dieser Nachprüfung greift
wieder die VERIFIED-Sperre (sofern nicht erneut etwas fällig ist).

## Acceptance Criteria

- **AC-1:** Urteile [BROKEN x4, VERIFIED] mit fälliger Nachprüfung: `limit_reached` liefert None (Start erlaubt); dasselbe für [BROKEN x3, VERIFIED].
- **AC-2:** Urteile [BROKEN x4, VERIFIED] ohne fällige Nachprüfung (oder ohne recheck-Funktion): Start bleibt gesperrt; nach einem weiteren VERIFIED ohne Fälligkeit ebenfalls.
- **AC-3:** Drei BROKEN mit BROKEN zuletzt bleiben gesperrt, auch wenn die Nachprüfung als fällig gemeldet wird; alle bisherigen Tests (#578, #1006, #1081) bleiben grün.

## Test Plan

`tests/test_agent_spawn_gate_1643.py` (zuerst rot, 2 Fälle), dazu `test_agent_spawn_gate_578.py` und `test_adversary_nachpruefung_1081.py`.

## Definition of Done

- Neue Tests grün, bestehende Gate-Tests grün, Notizdatei `changes/1643-…` vorhanden, Version veröffentlicht, Issue geschlossen.
