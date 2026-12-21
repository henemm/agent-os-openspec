---
spec_file: docs/specs/fast/cockpit-rechnerleiste-1370.md
spec_sha256: c746e290a61c91596f8b7e9d63b80d2a00f0744b4ca9125645ff848ca5bc76f3
spec_frozen_sha256: 148348d86ea932d4c234095d45a381301bcbe1ec4fcabb01b46ebd1b6d1e18ab
---

# PO-Briefing: cockpit-rechnerleiste-1370

- **Spec:** docs/specs/fast/cockpit-rechnerleiste-1370.md
- **Issue:** #1370
- **Erstellt:** 2026-12-21

## Was gebaut wird

Die Rechnerleiste im Cockpit klappt zu einer Zeile ein und zeigt zusätzlich den bisher fehlenden wild-server.

## Sichtbare Änderung

- **Heute:** Die Tabelle „Auslastung der Rechner“ ist immer offen und nimmt Platz weg; wild-server fehlt.
- **Danach:** Standardmäßig eine Zeile mit farbigen Marken, etwa „iMac 2/4 frei“, dann „Details“. Ein Klick klappt die Tabelle auf; die Wahl bleibt gemerkt. wild-server erscheint nur zur Anzeige.
- **Was wegfällt oder schlechter wird:** Die Tabelle ist nicht mehr dauerhaft sichtbar, sondern erst nach „Details“. Im schmalen Fenster werden Namen gekürzt („MB Pro“, „weg“).

## Definition of Done

Das Cockpit zeigt standardmäßig eine Markenzeile mit allen vier Rechnern inklusive wild-server, „Details“ öffnet die Tabelle, die Wahl bleibt erhalten.

## Wie geprüft wird

Automatische Tests und gerenderte Bilder mit erfundenen Daten belegen alles; der Test im echten Fenster mit allen vier Rechnern folgt später.

## Kritische Anmerkungen

- Der Test im echten Fenster auf Hennings Mac steht noch aus; bis dahin ist nur der Zeichen-Harness belegt.
- Der Test Plan ordnet die Kriterien nicht einzeln Tests zu; nur eine grobe Checkliste.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
