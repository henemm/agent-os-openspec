---
entity_id: fix-1044-stillstand-deferred
type: bugfix
---

# Kein Stillstand, wenn alles Offene zurückgestellt ist (#1044)

## Problem
`_bereit` startet Issues mit `status:deferred` nicht, `_steht` zählt sie aber als offene
Aufgabe. Ist nur Zurückgestelltes offen, meldet der Dirigent nach 15 Minuten `stillstand`.

## Lösung
`core/hooks/dirigent_po.py`, `_steht`: Sind alle Soll-Einträge erledigt oder zurückgestellt,
ist es kein Stillstand.

## Acceptance Criteria
- **AC-1:** Sind alle nicht erledigten Soll-Einträge zurückgestellt, entsteht kein Stillstand.
- **AC-2:** Gibt es daneben ein offenes, nicht zurückgestelltes Teil, wird Stillstand weiter gemeldet.

## Out of Scope
Automatisches Aufheben der Zurückstellung zum Termin (#1043).

## Scope
`core/hooks/dirigent_po.py` (wenige Zeilen), ein neuer Test, CHANGELOG und Versionsstand.

## Test Plan
`tests/test_dirigent_stillstand_deferred_1044.py`: nur Zurückgestelltes offen ergibt keine
Fragesitzung (AC-1); mit einem weiteren offenen Teil entsteht genau eine (AC-2).

## Definition of Done
Neuer Test erst rot, dann grün; alle Dirigent-Tests grün; Version veröffentlicht.
