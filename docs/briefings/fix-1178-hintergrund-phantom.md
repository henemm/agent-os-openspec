---
spec_file: docs/specs/fast/fix-1178-hintergrund-phantom.md
spec_sha256: 2c680778e45cdf2dcc916673f60084d8ef843c956ebd7e6e6090e2907defd492
spec_frozen_sha256: 55167383385fb81099c07f75972d25f094cf575e139c6c410356246c456a1701
---

# PO-Briefing: fix-1178-hintergrund-phantom

- **Spec:** docs/specs/fast/fix-1178-hintergrund-phantom.md
- **Issue:** #1178
- **Erstellt:** 2026-12-21

## Was gebaut wird

Eine Sitzung leert sich bei vollem Kontext wieder selbst, auch wenn alte Hintergrundaufgaben aus dem Gespräch davor stehen geblieben sind.

## Definition of Done

Bei einer Sitzung über der Schwelle mit nur alten, erledigten Hintergrundaufgaben wird automatisch geleert, und Fehler beim Leeren stehen mit Grund im Protokoll.

## Wie geprüft wird

Automatische Tests belegen jede der sechs Anforderungen; echtes Leeren in einer laufenden Herdr-Sitzung wird nicht ausprobiert.

## Kritische Anmerkungen

- Ursprungstext nennt das Phantom-Problem nicht; die Spec stützt sich auf einen Analyse-Kommentar, der mir nicht vorlag.
- Ob eine Aufgabe „alt“ ist, wird nur daran erkannt, dass ihre Kennung im Gesprächsprotokoll fehlt; Fehleinschätzung möglich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
