---
spec_file: docs/specs/fast/fix-791-ship-ci-none.md
spec_sha256: 689084a0d170dd7391a5ce03d3a158c5b86361ecabd47625c9660a15cf3478aa
spec_frozen_sha256: 138b50470077a00292fada447ca95f6e46194e531ca744b1509d73a30f2565e8
---

# PO-Briefing: fix-791-ship-ci-none

- **Spec:** docs/specs/fast/fix-791-ship-ci-none.md
- **Issue:** #791
- **Erstellt:** 2026-12-09

## Was gebaut wird

Die Auslieferung gilt „keine Prüfungen“ nur noch, wenn im Repository wirklich keine Pipeline existiert, sonst wartet sie weiter.

## Definition of Done

Bei verspätet startendem Testlauf wird nicht ausgeliefert, Repositories ohne Pipeline liefern weiter aus, alle Ship-Tests sind grün.

## Wie geprüft wird

Automatische Tests ohne Netz bilden je Anforderung ab; echtes GitHub-Verhalten mit realer Warteschlange wird nicht geprüft.

## Kritische Anmerkungen

- Gibt es nur frühere Läufe, aber keinen zum neuen Commit, endet die Auslieferung im Timeout statt zu mergen; bewusst sicher.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
