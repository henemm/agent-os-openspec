---
spec_file: docs/specs/modules/dirigent_sitzung_ohne_kennung.md
spec_sha256: 49454346a7d1e706c3bc190947d1bf2b34f7519fa53f055a3680bbbcd10f8fe3
spec_frozen_sha256: ac0af42efa63e6795970c3b36fd8b7863db69e46299b60dc108b420cb93e7e0e
---

# PO-Briefing: sitzung-anmelden

- **Spec:** docs/specs/modules/dirigent_sitzung_ohne_kennung.md
- **Issue:** #1061
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent startet Aufgaben nicht doppelt, wenn ein Bereichsname auf deren Nummer endet, und meldet unangemeldete Sitzungen.

## Definition of Done

Bei „Fundament #85“ startet #85 nicht erneut, und das Protokoll zeigt einmal „Sitzung ohne Kennung“.

## Wie geprüft wird

Tests mit erfundenen Daten belegen Erkennung, Startsperre und Einmal-Meldung, nicht das Verhalten mit echten Sitzungen.

## Kritische Anmerkungen

- Anmelde-Befehl aus dem Ticket fehlt (jetzt #1088); Anmelden geht nur durch Umbenennen von Hand.
- Der Auslöserfall bleibt offen: „Fundament #60“ mit Arbeit an #85 wird nicht erkannt.
- Die Meldung steht nur im Protokoll und wird dir nicht zugestellt.

## Freigabe-Frage

Gibst du Schritt 1 frei, obwohl Anmelde-Befehl und Erkennung des Falls „Fundament #60“ noch fehlen?

## Ampel

Ampel: rot
