---
spec_file: docs/specs/fast/fix-1126-lagebild-randfaelle.md
spec_sha256: 77ee92ab7e7235d4a303ddbcff90e3b31c1a535b28c77889d059a22762667762
spec_frozen_sha256: 9a320d17dbf053c77287901d1cef2501e5abf3f204d7c5d4cc1ef9d6a16873e5
---

# PO-Briefing: fix-1126-lagebild-randfaelle

- **Spec:** docs/specs/fast/fix-1126-lagebild-randfaelle.md
- **Issue:** #1126
- **Erstellt:** 2026-12-17

## Was gebaut wird

Das Lagebild zeigt auch bei Ausfällen, Schreibfehlern, gehaltenen Aufgaben und abgebrochenen Kopien den richtigen Stand.

## Definition of Done

Die drei Hauptfehler sind nachweislich behoben, drei kleine ebenfalls, zwei begründet belassen und die neue Version veröffentlicht.

## Wie geprüft wird

Automatische Tests stellen jeden der sieben Fälle mit erfundenen Daten nach; eine Abnahme von Hand auf echten Rechnern gibt es nicht.

## Kritische Anmerkungen

- Nie ermittelte Vorhaben können im selben Ablagebereich weiterhin verhindern, dass wartende Aufgaben als festhängend erscheinen.
- Langsame Kopien und veraltete Rechnerliste ohne Vorhaben bleiben bewusst bestehen; das Ticket erlaubt das.
- Die missverständliche Vorgänger-Meldung in der Seitenleiste bleibt vorerst; dafür entsteht ein Folge-Ticket.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
