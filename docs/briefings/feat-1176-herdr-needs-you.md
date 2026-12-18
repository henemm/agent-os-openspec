---
spec_file: docs/specs/fast/herdr-needs-you.md
spec_sha256: 9b4eb0b42fed693c2a60e23b8d3a71677ba98023a5033212be360c8bc0f220ca
spec_frozen_sha256: bec5101bf5f34d33028fe73ea6c7b0915563ab7a45e0a8fd0e6c0e6b33cc1f15
---

# PO-Briefing: feat-1176-herdr-needs-you

- **Spec:** docs/specs/fast/herdr-needs-you.md
- **Issue:** #1176
- **Erstellt:** 2026-12-17

## Was gebaut wird

Wartet eine Sitzung auf dein Wort, zeigt die Herdr-App sie mit Kurztext unter „Needs you“.

## Definition of Done

Eine auf dich wartende Sitzung steht unter „Needs you“ und verschwindet nach Antwort oder Sitzungsende; Testläufe erscheinen nicht.

## Wie geprüft wird

Automatische Tests prüfen Melden, Schweigen und Räumen; die Anzeige in der echten App probiert Claude von Hand.

## Kritische Anmerkungen

- „Auf allen Rechnern“ hat kein eigenes Kriterium; ältere Herdr-Versionen und Sitzungen ohne Herdr-App zeigen nichts.
- Wartende Sitzungen nehmen Nachrichten anderer Sitzungen, auch Rückmeldungen von Helfern, nur noch erzwungen an.
- Auch sonstige Fragen an dich erscheinen unter „Needs you“, nicht nur die genannten Freigabewörter und Gerätetests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
