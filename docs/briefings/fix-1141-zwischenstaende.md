---
spec_file: docs/specs/fix-1141-zwischenstaende.md
spec_sha256: a7e0c798126d85e8373febea654039109a9433d8673f217902d5b3e51b527cd1
spec_frozen_sha256: 3754acc807118a81b9877aa4cf1c6af83ae4b196a5e0ace2c1c646a20371d3f6
---

# PO-Briefing: fix-1141-zwischenstaende

- **Spec:** docs/specs/fix-1141-zwischenstaende.md
- **Issue:** #1141
- **Erstellt:** 2026-12-18

## Was gebaut wird

Das Nachziehen erkennt Reste eines abgebrochenen Nachziehens auch dann, wenn sie von einem älteren Zwischenstand stammen.

## Definition of Done

Der Server-Hauptordner mit den Resten vom Zwischenstand wird als heilbar eingestuft, geheilt und auf den aktuellen Stand gezogen.

## Wie geprüft wird

Automatische Tests mit echtem Git prüfen Zwischenstand, Anfang-Regeln, Fremddateien und Spitzenfall; der Echtnachweis auf dem Server folgt erst nach Release.

## Kritische Anmerkungen

- Umbenannte oder gelöschte Dateien gelten weiter als abweichend; solche Reste blockieren den Ordner wie bisher (dokumentierte Einschränkung).
- Echtbeleg auf dem Server ist erst nach Release möglich, nicht vorab durch Tests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
