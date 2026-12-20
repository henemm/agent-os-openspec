---
spec_file: docs/specs/fast/cockpit-uebersicht-1334.md
spec_sha256: 9253d13720f9fa9f86c67d3ea664d3ffc1f4d98d197c7ea35d7a2e2ac1fb4004
spec_frozen_sha256: 1d4b49348c240fd5dd3e75a08f6f297a20516386425ea02bba52c47776748463
---

# PO-Briefing: cockpit-uebersicht-leiste

- **Spec:** docs/specs/fast/cockpit-uebersicht-1334.md
- **Issue:** #1334
- **Erstellt:** 2026-12-20

## Was gebaut wird

Die Cockpit-Übersicht zeigt ohne Klick, welches Epic beauftragt ist, wie weit es ist und wie viele Sitzungen daran arbeiten.

## Sichtbare Änderung

- **Heute:** Oben Zahlenkacheln, darunter Epics mit Balken. Fragen und laufende Sitzungen stehen in Spalten; eine rechte Leiste klappt nur bei gewähltem Projekt aus. Welches Epic beauftragt ist, sieht man nicht.
- **Danach:** Links stehen die Epics mit Marke „beauftragt“, Fortschritt und Sitzungszahl, beauftragte zuerst. Rechts ist „Jetzt gerade“ immer da: Fragen, laufende Sitzungen, Nächstes, Heute fertig. Beispiel: „2 Epics beauftragt, an 1 wird gearbeitet“.
- **Was wegfällt oder schlechter wird:** Die Zahlenkacheln oben, der Kennzahlen-Filter samt „Filter aufheben“ und die ausklappbare rechte Leiste entfallen. Die Auslastungstabelle der Rechner bleibt; ihr Klick filtert weiter.

## Definition of Done

Die Übersicht zeigt beauftragte Epics mit Fortschritt und Sitzungszahl, die rechte Leiste ist immer sichtbar, Kacheln und Kennzahlen-Filter sind weg.

## Wie geprüft wird

Tests spielen alle Zustände mit erfundenen Daten durch und prüfen Texte, Zahlen, Reihenfolge; Aussehen, Abstände und Klicks bleiben ungeprüft.

## Kritische Anmerkungen

- Aussehen, Abstände und Klicks im echten Fenster sind nicht geprüft; das steht als offen im Issue.
- „Beauftragt“ erkennt das Cockpit nur an Markierungen lebender Terminals; ein abgestürzter Leitstand zählt nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
