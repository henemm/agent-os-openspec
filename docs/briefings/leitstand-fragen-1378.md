---
spec_file: docs/specs/fast/leitstand-fragen-1378.md
spec_sha256: de12fbf5e0ae1e7e12971018b30e020389baaae803851b20d9a15e4d5ee690e9
spec_frozen_sha256: 2aabb5fb466cccafd09b17f3a2ec8d6e19b7ec0d1a52f76912bf95de149b6c65
---

# PO-Briefing: leitstand-fragen-1378

- **Spec:** docs/specs/fast/leitstand-fragen-1378.md
- **Issue:** #1378
- **Erstellt:** 2026-12-21

## Was gebaut wird

Fragen deiner Arbeitssitzungen gehen samt ganzer Antwort zuerst an den Projekt-Leitstand.

## Sichtbare Änderung

- **Heute:** Wartende Sitzungen erscheinen als Karte bei dir; ein Standardsatz verdrängt teils ihre eigentliche Frage.
- **Danach:** Die Kurzmeldung nennt vorrangig die „❗ Du:“-Zeile der Sitzung. Läuft im Projekt ein Leitstand, erscheint zunächst keine Karte. Beispiel: Eine Sitzung wartet auf „go“; wartet sie nach 15 Minuten noch, siehst du die Karte. „override“ und „Test möglich“ kommen weiter sofort zu dir. Fragen an dich tragen immer Ticketnummer und Thema.
- **Was wegfällt oder schlechter wird:** Die sofortige Karte für Rückfrage, Erlaubnis, „approved“, „go“ und Arbeitsschritt; reicht der Leitstand nichts weiter, erfährst du davon 15 Minuten später. Fragen ohne Ticket sind nicht mehr möglich.

## Definition of Done

Eine Testfrage kommt vollständig beim Leitstand an, bei dir erscheint zunächst keine Karte, der Beleg steht im Ticket.

## Wie geprüft wird

Tests prüfen Weitergabe, Ausblenden und Abweisen; ein echter Lauf das Zusammenspiel, nicht aber, ob der Leitstand richtig entscheidet.

## Kritische Anmerkungen

- Anders als verlangt: Nach 15 Minuten kommen auch Technikfragen und Arbeitsschritte wieder zu dir.
- Verlangter automatischer Start eines fehlenden Leitstands fehlt (später, #1381); ohne Leitstand bleibt alles bei dir.
- „override“ und „Test möglich“ kommen weiter sofort zu dir, obwohl das Ticket „nie“ verlangt.

## Freigabe-Frage

Akzeptierst du Schritt eins ohne automatischen Leitstand-Start und mit Karten bei dir nach 15 Minuten, bei „override“ und „Test möglich“ sofort?

## Ampel

Ampel: rot
