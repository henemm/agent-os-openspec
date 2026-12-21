# PO-Briefing: leitstand-fragen-1378

- **Spec:** docs/specs/fast/leitstand-fragen-1378.md
- **Issue:** #1378
- **Erstellt:** 2026-12-21

## Was gebaut wird

Fragen deiner Arbeitssitzungen gehen an den Projekt-Leitstand; bei dir erscheint nur, was dich braucht.

## Sichtbare Änderung

- **Heute:** Wartende Sitzungen können als Karte bei dir landen, teils nur mit einem Standardsatz.
- **Danach:** Läuft im Projekt ein Leitstand, entsteht für Rückfragen, Erlaubnisse, Freigaben und Arbeitsschritte keine Karte mehr. Beispiel: Eine Sitzung wartet auf „go“, du siehst keine Karte, der Leitstand kümmert sich. Produktfragen reicht er dir mit Möglichkeiten und Empfehlung weiter. „override“ und „Test möglich“ kommen weiter direkt zu dir.
- **Was wegfällt oder schlechter wird:** Die direkten Karten für Rückfrage, Erlaubnis, „approved“, „go“ und Arbeitsschritt. Dass dort eine Sitzung wartet, siehst du nur noch in der Sitzung selbst.

## Definition of Done

Eine technische Testfrage kommt wörtlich beim Leitstand an, und in deinem Stapel erscheint keine Karte.

## Wie geprüft wird

Tests prüfen Ausblenden, Fragetext in der Weckmeldung und Abweisen unvollständiger Fragen; das echte Zusammenspiel nur ein Handtest.

## Kritische Anmerkungen

- Anders als verlangt: Fehlender Leitstand wird nicht gestartet (erst #1381); solange kommt alles zu dir.
- Reagiert ein laufender Leitstand nicht, merkt das niemand; die Karte bleibt ausgeblendet.
- Echten Fragetext gibt es nur mit „❗ Du:“-Zeile; sonst bekommt der Leitstand den Standardsatz.

## Freigabe-Frage

Reicht Schritt eins ohne automatischen Leitstand-Start, wobei „override“ und „Test möglich“ weiter direkt bei dir landen?

## Ampel

Ampel: rot
