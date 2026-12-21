# Mini-Spec: Projekte in der Übersicht als eigene, eingeklappt gleich hohe Blöcke (#1371)

## Was und warum

In der Cockpit-Übersicht laufen die Projekte ineinander, Zeilen werden abgeschnitten, und die Höhen sind sehr verschieden. Gebaut wird Entwurf A (Entscheidung des PO vom 21.12.2026, `docs/artifacts/cockpit-projektbloecke-1371/entwurf.html?v=a`).

## Änderung

- `core/herdr-app/openspec-cockpit/leiste.js`: `lkProjekt` zeichnet je Projekt einen Block (Rahmen, Abstand, Kopf mit großem Projektnamen), darunter eingeklappt genau zwei Zeilen fester Höhe und eine Fußzeile fester Höhe.
- `core/herdr-app/openspec-cockpit/modell.js`: die Auswahl der zwei Zeilen und der Fußzeilentext als reine Funktion.
- `docs/bedienung.md`, `changes/1371-*.md`, Tests.

Die Stufe „ein Projekt“ (nach Klick) und die Leiste „Jetzt gerade“ bleiben unverändert.

## Regeln

- Reihenfolge der zwei Zeilen: beauftragtes Epic vor Epic mit Frage vor Epic mit arbeitender Sitzung, sonst bisherige Reihenfolge.
- Gibt es Fragen oder Sitzungen ohne Epic, belegt „Ohne Epic“ die zweite Zeile (ohne Epics die erste).
- Die Fußzeile zählt die nicht gezeigten Epics, Unter-Epics mitgezählt. „davon M mit Frage“ zählt nicht gezeigte Epics mit eigener Frage, deren übergeordnetes Epic auch nicht gezeigt wird.

## Acceptance Criteria

- **AC-1:** Eingeklappt hat jeder Projektblock bei keinem, einem, drei (samt Unter-Epic) und mehr als zehn Epics genau zwei Zeilen und eine Fußzeile mit festen Höhen, also dieselbe Gesamthöhe; auch ruhende Projekte.
- **AC-2:** Die zwei Zeilen zeigen die wichtigsten Einträge nach den Regeln oben; eine leere zweite Zeile bleibt als Platz stehen.
- **AC-3:** Die Fußzeile lautet „Alle Epics sichtbar“, „+ 1 weiteres Epic“ oder „+ N weitere Epics“, bei verdeckten Fragen ergänzt um „· davon M mit Frage“.
- **AC-4:** Ein Klick auf „+ … weitere …“ zeigt alle Epics des Projekts, „weniger zeigen“ klappt wieder auf den festen Aufbau zu; der bisherige Aufklapp-Pfeil ruhender Projekte entfällt.
- **AC-5:** „Kein Epic offen“ steht in einem Block ohne Epics nur einmal.
- **AC-6:** Jeder Block hat einen eigenen Rahmen mit Abstand zum nächsten, der Projektname ist deutlich größer als ein Epic-Titel, und die Hervorhebung des gewählten Projekts umfasst den ganzen Block.
- **AC-7:** Die Liste hat genau einen Rollbalken, und kein Block schneidet Zeilen ab oder überlagert den nächsten; belegt im echten Fenster in breiter und schmaler Darstellung, mit erfundenen Daten.

## Offen beim Bau

Die Ursache der Rollbalken je Projekt und der abgeschnittenen Zeile ist noch nicht belegt; sie wird beim Bau im Fenster nachgestellt. Tests ohne Fenster belegen AC-7 nicht.

## Scope

Höchstens 2 Dateien App-Code (`leiste.js`, `modell.js`), etwa 60 Zeilen; dazu Doku, Notizdatei und Tests.

## Test Plan

Zuerst rot, dann grün, Zeichenweg über node mit nachgebildetem gpui (`tests/test_herdr_app_cockpit_1371.py`), nur erfundene Daten: gleiche Höhen (AC-1), Auswahl der Zeilen (AC-2), Fußzeilentexte (AC-3), Auf- und Zuklappen (AC-4), „Kein Epic offen“ einmal (AC-5), Rahmen und Hervorhebung (AC-6). Bestehende Tests mit geänderten Zahlen oder Pfeil werden angepasst. AC-7 per Fensterbild.

## Definition of Done

Tests grün, `herdr-app check` der zusammengesetzten Mod bestanden, Fensterbeleg im Ticket, ausgeliefert und auf dem MacBook Pro eingeschaltet.
