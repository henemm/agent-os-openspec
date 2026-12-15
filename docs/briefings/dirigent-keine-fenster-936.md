---
spec_file: docs/specs/fast/dirigent-stand-ohne-fenster-936.md
spec_sha256: 96a25e238d86fb73a0bc2aa234961c13fad3d3e93c1bbdc6ac7a45917641a822
spec_frozen_sha256: efd5395bec914909f73ee5210d97f2479f3a708e04e3a4f97660cf32034934d7
---

# PO-Briefing: dirigent-keine-fenster-936

- **Spec:** docs/specs/fast/dirigent-stand-ohne-fenster-936.md
- **Issue:** #936
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent-Dienst öffnet keine eigenen Fenster mehr, räumt alte weg, schreibt den Auftragsstand in eine Datei und meldet erledigte Aufträge ab.

## Definition of Done

Auf dem Server gibt es nach einem echten Lauf keinen Bereich „Dirigent …“ mehr, weitere Läufe legen keinen an, und die Stand-Datei wird gefüllt.

## Wie geprüft wird

Automatische Tests mit Attrappen weisen alle Anforderungen nach; der echte Serverlauf bleibt manuelle Abnahme, und die Anzeige im Bereich „Lage“ fehlt.

## Kritische Anmerkungen

- Der Stand ist vorerst nur eine Datei; sichtbar wird er erst durch ein separates Folge-Issue in der Infrastruktur.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
