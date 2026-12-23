# Mini-Spec: Themenblock verdrängt die Projektliste (#1490)

Problem: Seit #1380 steht über den Projekten der Übersicht der Themenblock („Mit dir zu klären“, „Für dich entschieden“). Er ist als `v_flex().flex_none().max_h(440)…overflow_y_scrollbar()` gebaut. Nachgestellt in der echten App (Sandbox-Fenster auf dem iMac, drei erfundene entschiedene Themen): der Block nimmt die vollen 440 Punkt ein, auch bei drei kurzen Zeilen, darunter bleibt leere Fläche, und die Projektzeilen sind nicht mehr zu sehen. Ursache: die Scrollbalken-Hülle von `overflow_y_scrollbar()` füllt die Höchsthöhe; mit dem schlichten `overflow_y_scroll()` (gleiche Höchsthöhe) ist der Block nur so hoch wie sein Inhalt und die Projektzeilen stehen darunter (ebenfalls in der echten App belegt).

Zweiter Fehler: Unter „Für dich entschieden“ stehen alle entschiedenen Themen der letzten 7 Tage, auch die, die der PO selbst entschieden hat. Es gibt kein Feld, wer entschieden hat.

## Acceptance Criteria
- **AC-1:** Given der Themenblock in `core/herdr-app/openspec-cockpit/main.js` (`themenBloecke`) / When er gezeichnet wird / Then ist er ein Scrollbereich mit `overflow_y_scroll()` und Höchsthöhe 440, ohne `overflow_y_scrollbar()`: er ist nur so hoch wie seine Einträge, reicht der Platz nicht, rollt er innerhalb von 440 Punkt. Ein Test prüft das am Quelltext und ist mit dem bisherigen Aufbau rot.
- **AC-2:** Given ein offenes Thema / When der Leitstand `entscheidung.py schliessen --ticket … --thema … --satz … --von leitstand` aufruft / Then steht im Thema zusätzlich `entschieden_von: "Leitstand"`; ohne `--von` oder mit `--von po` steht `entschieden_von: "PO"`. Ein anderer Wert für `--von` ist ein Fehler, nichts wird geschrieben und nichts am Ticket kommentiert.
- **AC-3:** Given entschiedene Themen / When die Übersicht „Für dich entschieden“ berechnet wird (`themen.js zeilen`) / Then erscheint ein Thema nur, wenn `entschieden_von` gleich „Leitstand“ ist und die Entscheidung höchstens 24 Stunden zurückliegt; höchstens 5, neueste zuerst. Themen ohne `entschieden_von` (alle bisherigen) und Entscheidungen des PO erscheinen nie.
- **AC-4:** Given `core/agents/leitstand.md` (und die generierte Kopie `.claude/agents/leitstand.md`) / Then sagt die Anleitung: Hat der PO entschieden, `schliessen` ohne `--von`; hat der Leitstand selbst für den PO entschieden, `schliessen … --von leitstand`. `docs/bedienung.md` nennt bei „Für dich entschieden“ die neue Regel (nur Entscheidungen des Leitstands, letzte 24 Stunden).
- **AC-5:** Given die echte App (Herdr, Ansicht „Cockpit“, Sandbox-Fenster mit erfundenen Themen) / When `herdr-app shot` in drei Zuständen aufgenommen wird (nur Entschiedenes, nur Offenes, gar nichts) / Then sind auf allen drei Bildern Projektzeilen der Übersicht zu sehen; die Bilder stehen im Issue.
- **AC-6:** Given die Auslieferung / Then ist das Cockpit auf dem MacBook Pro und dem iMac mit `scripts/herdr_app_cockpit.py einrichten` eingerichtet.

## Begründung 24 Stunden
Was der Leitstand über Nacht entschieden hat, steht am Morgen noch da; Älteres hat der PO gesehen oder es ist erledigt und wäre nur noch Lärm. Alternative: 7 Tage beibehalten und nur nach `entschieden_von` filtern; kippt, wenn der PO Entscheidungen auch nach Tagen noch oben sehen will.

## Was darf sich nicht ändern
- „Mit dir zu klären“ (Karten, Reihenfolge, Knöpfe), die Gesprächsansicht und „Anders machen“ bleiben unverändert.
- Ohne Themen fehlt der Block ganz (AC-2 aus #1380).
- `schliessen` kommentiert wie bisher am Ticket und entfernt die Labels; die Aufräumregel nach 30 Tagen (#1396) bleibt.

## Manuelle Test-Schritte
1. Keine (Nachweis per `herdr-app shot`, AC-5).

## Scope
- **Affected Files:** `core/herdr-app/openspec-cockpit/main.js`, `core/herdr-app/openspec-cockpit/themen.js`, `scripts/entscheidung.py`, `core/agents/leitstand.md` (+ `.claude/agents/leitstand.md`), `docs/bedienung.md`, `tests/test_cockpit_themenblock_1490.py`, bestehende Tests in `tests/test_herdr_app_uebersicht_1380.py` (Fixtures mit `entschieden_von`, 24 Stunden), `changes/1490-cockpit-themenblock.md`
- **Estimated Changes:** ~15 Zeilen App-Code
- Überschneidung mit #1489 (gleiche Dateien `entscheidung.py`, `themen.js`, `leitstand.md`, andere Funktionen): nach dessen Auslieferung auf den neuen Hauptstand bringen.

## Definition of Done
- [ ] Jede AC 1–4 durch automatischen Test belegt, zuerst rot
- [ ] Drei Bilder der echten App im Issue (AC-5), Cockpit auf MacBook Pro und iMac eingerichtet (AC-6)
- [ ] Bestehende Themen-Tests (1379, 1380, 1401) grün

## Test Plan
- `pytest tests/test_cockpit_themenblock_1490.py` (neu, je AC 1–4 mindestens ein Test, zuerst rot; `themen.js` per `node`, `entscheidung.py` mit `GH`-Attrappe und `OPENSPEC_THEMEN_DIR` im Temp-Ordner)
- `pytest tests/test_herdr_app_uebersicht_1380.py tests/test_leitstand_themen_1379.py tests/test_leitstand_themen_1401.py` (Regression)
