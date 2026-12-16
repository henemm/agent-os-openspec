---
spec_file: docs/specs/fix-1006-nachpruefung-neuer-hauptstand.md
spec_sha256: ac433a2217411aaa4548cc20cfc6b9d23f00b4628abe8878e9e96b61a0d12998
spec_frozen_sha256: 09fd8998b6a6bebd25d8aae83123794226bec22076e89f23320ce3921c045e72
---

# PO-Briefing: fix-1006-nachpruefung-neuer-hauptstand

- **Spec:** docs/specs/fix-1006-nachpruefung-neuer-hauptstand.md
- **Issue:** #1006
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach neuem Hauptstand darf Claude eine ungültig gewordene Prüfung selbst wiederholen, ohne dass du etwas tippst.

## Definition of Done

Nach einem neuen Hauptstand mit geänderter geprüfter Datei startet die Nachprüfung ohne „override“ und erscheint in der Fußzeile als Claudes Schritt.

## Wie geprüft wird

Automatische Tests belegen Sperre, Freigabe und Anzeige in nachgestellten Fällen, nicht aber, dass Claude die Nachprüfung im Alltag wirklich ausführt.

## Kritische Anmerkungen

- Auch eigene Nachbesserungen öffnen die Nachprüfung, wenn der Hauptstand dieselbe Datei geändert hat; bewusst so.
- Override bleibt nötig bei Prüfnachweisen ohne gemerkten Ausgangsstand und nach zwei durchgefallenen Prüfungen.
- In der Abschlussphase erscheint der Hinweis nur, solange die Auslieferung aussteht oder gescheitert ist.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
