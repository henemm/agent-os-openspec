---
spec_file: docs/specs/fast/fix-1613-selbst-clear.md
spec_sha256: 51c20c066369b712e05e2d75fb4cff4a1ffb29372e06276f796efb0d1e14837c
spec_frozen_sha256: a9667b09192a74fe7936a2d0a5216a4daa1f66e67f9b6e702d1a9e281e0e1cf1
---

# PO-Briefing: fix-1613-selbst-clear

- **Spec:** docs/specs/fast/fix-1613-selbst-clear.md
- **Issue:** #1613
- **Erstellt:** 2026-12-25

## Was gebaut wird

Eine Sitzung, die sich selbst leeren will, bleibt nicht mehr hängen, und der Leitstand erfährt von ruhenden Sitzungen.

## Sichtbare Änderung

- **Heute:** Bleibt /clear in der Eingabezeile stehen, steht die Sitzung stundenlang still. Der Leitstand meldet ruhende Sitzungen nicht.
- **Danach:** Der Helfer wartet bis zu 15 Sekunden auf die Eingabe, drückt Enter bei Bedarf einmal erneut und startet sonst eine Ersatzsitzung. Ruht eine Sitzung über 10 Minuten, obwohl Claude am Zug ist, meldet der Leitstand sie einmal, auch bei ⏳.
- **Was wegfällt oder schlechter wird:** Nichts. Der Helferlauf dauert im Fehlerfall bis zu 15 Sekunden länger.

## Definition of Done

Neue Tests für alle sechs Kriterien laufen grün, ebenso die bestehenden Tests zu Kontext-Helfer und Leitstand-Warter.

## Wie geprüft wird

Automatische Tests mit gefälschter Umgebung weisen jedes Verhalten nach; echtes Verhalten in der Herdr-App und der Grund der 10-Sekunden-Verzögerung bleiben ungeprüft.

## Kritische Anmerkungen

- Das Ticket sagt „Eingabe wiederholen"; die Spec liest die Zeile länger mit und tippt nicht neu, nur Enter wird wiederholt.
- Stillstandsfrist von 10 Minuten ist festgelegt, das Ticket sagt nur „einige Minuten".

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
