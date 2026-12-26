---
spec_file: docs/specs/fast/pruefer-protokoll-weg.md
spec_sha256: 49c0e5c0fde43d400fc8549f36d45957e384c85e63e7c40ac83c24091e17f1a1
spec_frozen_sha256: 1f977f1aaefe89c0d4260b5b88eb0505ee2403b62578358676e8edd0efd9b5bf
---

# PO-Briefing: pruefer-protokoll-weg

- **Spec:** docs/specs/fast/pruefer-protokoll-weg.md
- **Issue:** #1650
- **Erstellt:** 2026-12-26

## Was gebaut wird

Der Prüfer schreibt sein Protokoll über feste, nur anhängende Befehle, damit der Auto-Modus ihn nicht mehr sperrt.

## Definition of Done

Eine Gegenprüfung mit zweiter Runde schreibt im Auto-Modus ihr Protokoll, hakt ab und stempelt ohne Sperre.

## Wie geprüft wird

Automatische Tests belegen Befehle, Nummerierung, Gültigkeit und Anleitungstexte; das Ausbleiben der Sperre zeigt erst ein späterer Echtlauf.

## Kritische Anmerkungen

- Das Fertig-Kriterium (Echtlauf im Auto-Modus) hat keinen automatischen Test; Nachweis erst nach Veröffentlichung.
- Der Klassifikator könnte auch die neuen Befehle sperren; das zeigt sich erst im Echtlauf.
- Die Hauptsitzung legt das Protokoll nicht mehr an, das tut der Prüfer selbst; so verlangt es der Auftrag.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
