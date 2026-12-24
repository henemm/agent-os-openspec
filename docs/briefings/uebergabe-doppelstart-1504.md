---
spec_file: docs/specs/fast/uebergabe-doppelstart-1504.md
spec_sha256: 769c20ff8a86c6511cb9e7975c5b81255a11ecb240a8580fc36be55c0e22fbb9
spec_frozen_sha256: d8bc02c0a8c319639846cd1051e91a7497e550c9186a1aedcce7a4b6abb164a1
---

# PO-Briefing: uebergabe-doppelstart-1504

- **Spec:** docs/specs/fast/uebergabe-doppelstart-1504.md
- **Issue:** #1504
- **Erstellt:** 2026-12-24

## Was gebaut wird

Eine Übergabe startet auch nach einer Fehlermeldung des Fensterprogramms genau eine neue Sitzung statt zwei.

## Definition of Done

Nach einer Übergabe mit gemeldetem Fehler, aber angelegtem Bereich, läuft nur eine Nachfolgerin; ohne angelegten Bereich startet weiterhin genau eine.

## Wie geprüft wird

Automatische Tests mit simulierter Fensterwelt prüfen Fehler mit und ohne angelegten Bereich sowie fremde Terminals; der Erfolgsfall bleibt nur durch bestehende Tests abgedeckt.

## Kritische Anmerkungen

- Unveränderter Erfolgs- und Zeitlimit-Weg (Kriterium 4) hat keinen neuen Test, nur die bestehenden Tests dienen als Absicherung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
