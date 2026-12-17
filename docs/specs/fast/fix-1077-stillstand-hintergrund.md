# Mini-Spec: fix-1077-stillstand-hintergrund (Issue #1077)

Der Dirigent meldet „Stillstand“, obwohl eine Sitzung nach dem letzten Workflow-Schritt noch auf
die Auslieferung wartet (laufender Hintergrundbefehl oder Wartevermerk). Ursache:
`dirigent_po._steht` zählt eine Sitzung in `phase8_complete` nie als lebend.

## Entscheidung

Das Ticket gilt für jede Phase. Vor `phase8_complete` ist es schon heute erfüllt: `_steht` zählt
dort jede nicht auf den PO wartende Sitzung als lebend, und für eine wartende entsteht
`melden_wartet`, was die Stillstandsmeldung unterdrückt. Ein Test sichert das ab (AC-6); ein
hängender Befehl fällt dort weiter über `melden_haenger` nach 180 Minuten auf. Zu ändern ist nur
`phase8_complete`.

Eine Sitzung in `phase8_complete` zählt für den Stillstand als wartend, wenn eines zutrifft:

- `hintergrund` gesetzt, `wartet` gefüllt oder `agent_status == "working"`, jeweils höchstens
  `dirigent.OBERGRENZE_S` (180 min) ab `seit`;
- `wartet_bis` liegt in der Zukunft (`dirigent._frist`).

Fehlt `seit`, gilt die Sitzung als gerade erst beobachtet (wie in `_sitzung_aktion`).
Das gilt auch, wenn die Sitzung zugleich als auf den PO wartend gelesen wird: Vor Phase 8 bleibt
der Dienst in diesem Fall ebenfalls still (`melden_wartet`).

## Scope

- In: `core/hooks/dirigent_po.py`, `tests/`, `docs/dirigent.md`, CHANGELOG, Version.
- Out: `_sitzung_aktion` und Platzbelegung, Sitzungen ohne Kennung (`besetzt`), #1143, #1144.

## Was darf sich nicht ändern

- Verhalten für Sitzungen vor `phase8_complete` und die Wartezeit `STILLSTAND_S` (15 min).
- Eine Sitzung in `phase8_complete` ohne die genannten Merkmale meldet wie bisher.
- Eine solche Sitzung belegt weiterhin keinen Platz (#891).

## Acceptance Criteria

- **AC-1:** Eine Sitzung in `phase8_complete` mit `done` oder `idle` und laufendem Hintergrundbefehl löst innerhalb von 180 Minuten auch nach 15 Minuten keine Stillstandsmeldung aus.
- **AC-2:** Eine Sitzung in `phase8_complete` mit gefülltem Wartevermerk oder Status `working` löst innerhalb von 180 Minuten keine Stillstandsmeldung aus.
- **AC-3:** Eine Sitzung in `phase8_complete` mit `wartet_bis` in der Zukunft löst keine Stillstandsmeldung aus, auch wenn sie länger als 180 Minuten unverändert ist.
- **AC-4:** Ohne Hintergrundbefehl, Wartevermerk, `working` oder künftige Frist wird Stillstand wie bisher nach 15 Minuten gemeldet; eine abgelaufene Frist zählt nicht.
- **AC-5:** Bleiben Hintergrundbefehl oder Wartevermerk länger als 180 Minuten unverändert, wird nach den weiteren 15 Minuten Stillstand gemeldet.
- **AC-6:** Eine Sitzung vor `phase8_complete` mit `done` oder `idle` und laufendem Hintergrundbefehl löst auch nach 15 Minuten keine Stillstandsmeldung aus.

## Test Plan

- Neue Testdatei `tests/test_dirigent_stillstand_hintergrund_1077.py`, je AC mindestens ein Test
  über `dirigent_po.stillstand` (RED zuerst), danach ganze Suite mit `pytest -n 4`.

## Definition of Done

AC-1 bis AC-6, Suite und CI grün, Version veröffentlicht, Kommentar mit Beleg im Issue.
